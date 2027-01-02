//! Round 29 E79 (REGISTRY-29.md): an opt-in first-wave grant clock that keeps the real ACK (sent only after every
//! first-wave write) and at most one outstanding grant, with four registered policies:
//!
//! - `Strict` (A, the 28L / E78 rule): next write >= previous ACK + S.
//! - `Fixed` (C): next write >= previous ACK + max(1, S - 700,000 ns); a fixed compensation, no interval guarantee.
//! - `Write` (W): next write >= max(previous ACK, previous GRANT write + S).
//! - `Virtual` (V): a virtual timestamp v; next write >= max(eligible, v + S); on a validated ACK,
//!   v = max(earliest, ack - B) with B = floor(S/3). Every later write is at least (j - i)S - B after any earlier
//!   ACK, and no idle time is banked (v never falls below the last earliest write).
//!
//! The clock is pure integer nanoseconds on one issuer's monotonic clock. [`Clock::due`] has no side effects;
//! [`Clock::issue`] and [`Clock::accept_ack`] validate everything before changing state, so a rejected call leaves
//! the clock exactly as it was. Embed it directly in a dispatcher; it needs no threads or allocation.

/// The registered fixed compensation of policy C (ns), chosen once from the disclosed 28L mean.
pub const C_COMP_NS: u64 = 700_000;

/// Which registered recurrence the clock enforces.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Policy {
    /// A: previous ACK + S.
    Strict,
    /// C: previous ACK + max(1, S - 700 us).
    Fixed,
    /// W: max(previous ACK, previous write + S).
    Write,
    /// V: max(eligible, v + S), v = max(earliest, ack - B).
    Virtual,
}

impl Policy {
    /// Parses the registry letter.
    pub fn parse(s: &str) -> Option<Policy> {
        match s {
            "A" => Some(Policy::Strict),
            "C" => Some(Policy::Fixed),
            "W" => Some(Policy::Write),
            "V" => Some(Policy::Virtual),
            _ => None,
        }
    }

    /// The registry letter.
    pub fn letter(self) -> &'static str {
        match self {
            Policy::Strict => "A",
            Policy::Fixed => "C",
            Policy::Write => "W",
            Policy::Virtual => "V",
        }
    }
}

/// Every refusal. None of them changes the clock.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ClockError {
    /// S = 0, or B >= S, or B != 0 for a policy without a tolerance.
    BadGap,
    /// A queued (eligible) time earlier than the previous one.
    EligibleDecreased,
    /// A second grant while one is outstanding.
    Busy,
    /// An issue before the due time.
    Early,
    /// An ordinal other than the next one.
    Ordinal,
    /// An ACK with no outstanding grant, for another ordinal, or a duplicate.
    WrongAck,
    /// An ACK timestamp before its grant write.
    AckBeforeWrite,
    /// Arithmetic overflow.
    Overflow,
}

impl std::fmt::Display for ClockError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{self:?}")
    }
}

/// The outstanding grant.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Pending {
    pub ordinal: u64,
    pub queued: u64,
    pub earliest: u64,
    pub written: u64,
}

/// The grant clock of one logical stream (one sequencer).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Clock {
    policy: Policy,
    gap: u64,
    tolerance: u64,
    virtual_ns: Option<u64>,
    last_ack: Option<u64>,
    last_write: Option<u64>,
    last_queued: Option<u64>,
    in_flight: Option<Pending>,
    next: u64,
}

fn add(a: u64, b: u64) -> Result<u64, ClockError> {
    a.checked_add(b).ok_or(ClockError::Overflow)
}

impl Clock {
    /// A fresh clock. `tolerance` is B (must be 0 unless the policy is V, and < gap).
    pub fn new(policy: Policy, gap: u64, tolerance: u64) -> Result<Clock, ClockError> {
        if gap == 0 || tolerance >= gap || (policy != Policy::Virtual && tolerance != 0) {
            return Err(ClockError::BadGap);
        }
        Ok(Clock {
            policy,
            gap,
            tolerance,
            virtual_ns: None,
            last_ack: None,
            last_write: None,
            last_queued: None,
            in_flight: None,
            next: 0,
        })
    }

    /// The registered B for V: floor(S/3).
    pub fn default_tolerance(gap: u64) -> u64 {
        gap / 3
    }

    pub fn policy(&self) -> Policy {
        self.policy
    }
    pub fn gap(&self) -> u64 {
        self.gap
    }
    pub fn tolerance(&self) -> u64 {
        self.tolerance
    }
    pub fn virtual_ns(&self) -> Option<u64> {
        self.virtual_ns
    }
    pub fn in_flight(&self) -> Option<Pending> {
        self.in_flight
    }
    pub fn next_ordinal(&self) -> u64 {
        self.next
    }

    /// Earliest allowed write for a ticket queued at `queued`. Pure.
    pub fn due(&self, queued: u64) -> Result<u64, ClockError> {
        if let Some(q) = self.last_queued {
            if queued < q {
                return Err(ClockError::EligibleDecreased);
            }
        }
        let mut r = queued;
        match self.policy {
            Policy::Virtual => {
                if let Some(v) = self.virtual_ns {
                    r = r.max(add(v, self.gap)?);
                }
            }
            Policy::Strict => {
                if let Some(a) = self.last_ack {
                    r = r.max(add(a, self.gap)?);
                }
            }
            Policy::Fixed => {
                if let Some(a) = self.last_ack {
                    r = r.max(add(a, self.gap.saturating_sub(C_COMP_NS).max(1))?);
                }
            }
            Policy::Write => {
                if let Some(a) = self.last_ack {
                    r = r.max(a);
                }
                if let Some(w) = self.last_write {
                    r = r.max(add(w, self.gap)?);
                }
            }
        }
        Ok(r)
    }

    /// Records the GRANT write of ticket `id` at `now`. One outstanding grant; `now >= due(queued)`.
    pub fn issue(&mut self, id: u64, queued: u64, now: u64) -> Result<Pending, ClockError> {
        if self.in_flight.is_some() {
            return Err(ClockError::Busy);
        }
        if id != self.next {
            return Err(ClockError::Ordinal);
        }
        let e = self.due(queued)?;
        if now < e {
            return Err(ClockError::Early);
        }
        let p = Pending {
            ordinal: id,
            queued,
            earliest: e,
            written: now,
        };
        self.in_flight = Some(p);
        self.last_write = Some(now);
        self.last_queued = Some(queued);
        Ok(p)
    }

    /// Accepts the ACK of the outstanding grant at `now` (after every first-wave write). Returns the committed state
    /// (V: the new virtual timestamp; other policies: the ACK time).
    pub fn accept_ack(&mut self, id: u64, now: u64) -> Result<u64, ClockError> {
        let p = match self.in_flight {
            Some(p) if p.ordinal == id => p,
            _ => return Err(ClockError::WrongAck),
        };
        if now < p.written {
            return Err(ClockError::AckBeforeWrite);
        }
        let next = add(self.next, 1)?;
        let committed = match self.policy {
            Policy::Virtual => {
                let v = p.earliest.max(now.saturating_sub(self.tolerance));
                self.virtual_ns = Some(v);
                v
            }
            _ => now,
        };
        self.last_ack = Some(now);
        self.in_flight = None;
        self.next = next;
        Ok(committed)
    }

    /// Fences the clock after an epoch change: the next write waits at least one gap after `now` (or the last ACK).
    pub fn fence(&mut self, now: u64) -> Result<(), ClockError> {
        if self.in_flight.is_some() {
            return Err(ClockError::Busy);
        }
        let t = now.max(self.last_ack.unwrap_or(0));
        self.virtual_ns = Some(t);
        self.last_ack = Some(t);
        self.last_write = Some(t);
        Ok(())
    }
}

/// Offline replay of one stream: eligible times and cycled (o, h) pairs -> rows (earliest, write, ack, committed).
pub fn replay(
    policy: Policy,
    gap: u64,
    tolerance: u64,
    eligible: &[u64],
    pairs: &[(u64, u64)],
    offset: usize,
) -> Result<Vec<[u64; 4]>, ClockError> {
    if pairs.is_empty() {
        return Err(ClockError::BadGap);
    }
    let mut c = Clock::new(
        policy,
        gap,
        if policy == Policy::Virtual {
            tolerance
        } else {
            0
        },
    )?;
    let mut out = Vec::with_capacity(eligible.len());
    for (j, &e) in eligible.iter().enumerate() {
        let (o, h) = pairs[(offset + j) % pairs.len()];
        let r = c.due(e)?;
        let w = add(r, o)?;
        c.issue(j as u64, e, w)?;
        let a = add(w, h)?;
        let v = c.accept_ack(j as u64, a)?;
        out.push([r, w, a, v]);
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn worked_example() {
        let e = [0u64; 5];
        let p: Vec<(u64, u64)> = [2u64, 3, 11, 2, 1].iter().map(|&b| (0, b)).collect();
        let v = replay(Policy::Virtual, 12, 4, &e, &p, 0).unwrap();
        assert_eq!(
            v.iter().map(|x| x[0]).collect::<Vec<_>>(),
            vec![0, 12, 24, 43, 55]
        );
        assert_eq!(
            v.iter().map(|x| x[2]).collect::<Vec<_>>(),
            vec![2, 15, 35, 45, 56]
        );
        let a = replay(Policy::Strict, 12, 0, &e, &p, 0).unwrap();
        assert_eq!(
            a.iter().map(|x| x[0]).collect::<Vec<_>>(),
            vec![0, 14, 29, 52, 66]
        );
        assert!(v[3][1] - v[2][2] >= 8);
    }

    #[test]
    fn refusals_leave_state() {
        let mut c = Clock::new(Policy::Virtual, 12, 4).unwrap();
        c.issue(0, 0, 0).unwrap();
        let before = c.clone();
        assert_eq!(c.issue(1, 0, 100), Err(ClockError::Busy));
        assert_eq!(c.accept_ack(1, 5), Err(ClockError::WrongAck));
        assert_eq!(before, c);
        c.accept_ack(0, 11).unwrap();
        assert_eq!(c.accept_ack(0, 12), Err(ClockError::WrongAck)); // duplicate
        let before = c.clone();
        assert_eq!(c.issue(1, 0, 18), Err(ClockError::Early)); // due = max(0, 7 + 12) = 19
        assert_eq!(c.issue(2, 0, 50), Err(ClockError::Ordinal));
        assert_eq!(before, c);
        assert_eq!(Clock::new(Policy::Virtual, 12, 12), Err(ClockError::BadGap));
        assert_eq!(Clock::new(Policy::Strict, 12, 1), Err(ClockError::BadGap));
        let mut o = Clock::new(Policy::Strict, u64::MAX, 0).unwrap();
        o.issue(0, 0, 0).unwrap();
        o.accept_ack(0, 5).unwrap();
        assert_eq!(o.due(0), Err(ClockError::Overflow));
    }

    #[test]
    fn zero_tolerance_is_strict() {
        let e = [0u64, 3, 3, 40, 41];
        let p = [(1u64, 5u64), (0, 17), (4, 0)];
        let v = replay(Policy::Virtual, 12, 0, &e, &p, 1).unwrap();
        let a = replay(Policy::Strict, 12, 0, &e, &p, 1).unwrap();
        assert_eq!(
            v.iter().map(|x| x[..3].to_vec()).collect::<Vec<_>>(),
            a.iter().map(|x| x[..3].to_vec()).collect::<Vec<_>>()
        );
    }

    #[test]
    fn no_idle_credit_and_fence() {
        let mut c = Clock::new(Policy::Virtual, 12, 4).unwrap();
        c.issue(0, 0, 0).unwrap();
        c.accept_ack(0, 1).unwrap();
        // long idle: the ticket queued at 1,000 is due at 1,000, the next at 1,012 at the earliest
        c.issue(1, 1000, 1000).unwrap();
        c.accept_ack(1, 1001).unwrap();
        assert_eq!(c.due(1000).unwrap(), 1012);
        c.fence(5000).unwrap();
        assert_eq!(c.due(1000).unwrap(), 5012);
    }
}
