//! 28J E75 (REGISTRY-28J.md): an optional first-wave admission gate. Nothing in the engine calls it by default.
//!
//! One ordered stream of cache misses, integer nanoseconds on one monotonic clock. Each parent asks for one grant
//! before its shallow first wave; keyed repairs and evidence of a granted parent never ask again. Four release rules:
//!
//! - `Immediate` (F): `u_j = a_j` (the unmodified engine).
//! - `Uniform` (S): `u_j = max(a_j, u_(j-1) + ceil(pair/2))`, ordinary uniform spacing at the same nominal capacity.
//! - `Pair` (K): `u_j = max(a_j, u_(j-1), u_(j-2) + pair)`, two credits per pair gap, no adjacent guard.
//! - `TwoGap` (T): `u_j = max(a_j, u_(j-1) + adjacent, u_(j-2) + pair)`, the two-gap rule.
//!
//! `pair_ns` (G) and `adjacent_ns` (δ) come from the alternating replica banks: with `x[h][t]` the reserved disk
//! time of owner h on C0 turn t, G = max over owners of x0 + x1 and δ = max over owners of min(x0, x1), taken over
//! the healthy plan and every single-owner loss ([`plan`]). The rule keeps every window of consecutive releases
//! within one dominant turn plus the elapsed time, for every owner and either starting turn. That is a statement
//! about the predicted average work per turn; a parent's real keyed repairs can still land on one owner later, and
//! the gate never skips or reserves them.
//!
//! [`Gate::earliest`] has no side effects. [`Gate::commit`] takes the actual dispatch instant (never a future target)
//! so a late wake-up or a pause is followed by spacing from what really happened, never by a burst of expired slots.

use std::fmt;

/// Which release rule the gate applies.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Policy {
    /// F: dispatch at arrival.
    Immediate,
    /// S: one gap of ceil(pair/2) between consecutive grants.
    Uniform,
    /// K: at most two grants per pair gap.
    Pair,
    /// T: adjacent gap and pair gap.
    TwoGap,
}

impl Policy {
    /// Parses the registry letter or the long name.
    pub fn parse(s: &str) -> Option<Policy> {
        match s {
            "F" | "immediate" => Some(Policy::Immediate),
            "S" | "uniform" => Some(Policy::Uniform),
            "K" | "pair" => Some(Policy::Pair),
            "T" | "two-gap" => Some(Policy::TwoGap),
            _ => None,
        }
    }

    /// The registry letter.
    pub fn letter(self) -> &'static str {
        match self {
            Policy::Immediate => "F",
            Policy::Uniform => "S",
            Policy::Pair => "K",
            Policy::TwoGap => "T",
        }
    }
}

/// Every way a gate refuses work. None of them consumes gate state.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GateError {
    /// A sum left the u64 range.
    Overflow,
    /// An arrival earlier than the previous one.
    ArrivalDecreased,
    /// A commit before the earliest admissible instant.
    EarlyCommit,
    /// A commit before the previous grant.
    CommitDecreased,
    /// 2 * adjacent > pair, or a paced policy with a zero pair gap.
    ImpossibleGaps,
}

impl fmt::Display for GateError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let s = match self {
            GateError::Overflow => "overflow",
            GateError::ArrivalDecreased => "arrival decreased",
            GateError::EarlyCommit => "commit before the earliest admissible instant",
            GateError::CommitDecreased => "commit before the previous grant",
            GateError::ImpossibleGaps => "impossible gap pair",
        };
        f.write_str(s)
    }
}

impl std::error::Error for GateError {}

/// The admission state: the two most recent actual grants and the last arrival.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Gate {
    policy: Policy,
    adjacent_ns: u64,
    pair_ns: u64,
    older: Option<u64>,
    last: Option<u64>,
    last_arrival: Option<u64>,
}

impl Gate {
    /// A gate with no history. Paced policies need `pair_ns > 0` and `2 * adjacent_ns <= pair_ns`.
    pub fn new(policy: Policy, pair_ns: u64, adjacent_ns: u64) -> Result<Gate, GateError> {
        if policy != Policy::Immediate {
            let twice = adjacent_ns.checked_mul(2).ok_or(GateError::Overflow)?;
            if pair_ns == 0 || twice > pair_ns {
                return Err(GateError::ImpossibleGaps);
            }
        }
        Ok(Gate {
            policy,
            adjacent_ns,
            pair_ns,
            older: None,
            last: None,
            last_arrival: None,
        })
    }

    /// The policy in force.
    pub fn policy(&self) -> Policy {
        self.policy
    }

    /// (pair_ns, adjacent_ns).
    pub fn gaps(&self) -> (u64, u64) {
        (self.pair_ns, self.adjacent_ns)
    }

    /// The earliest instant at which a parent that became eligible at `arrival_ns` may be dispatched.
    pub fn earliest(&self, arrival_ns: u64) -> Result<u64, GateError> {
        if let Some(a) = self.last_arrival {
            if arrival_ns < a {
                return Err(GateError::ArrivalDecreased);
            }
        }
        let mut u = arrival_ns;
        let add = |x: u64, y: u64| x.checked_add(y).ok_or(GateError::Overflow);
        match self.policy {
            Policy::Immediate => {}
            Policy::Uniform => {
                if let Some(l) = self.last {
                    u = u.max(add(l, self.pair_ns.div_ceil(2))?);
                }
            }
            Policy::Pair => {
                if let Some(l) = self.last {
                    u = u.max(l);
                }
                if let Some(o) = self.older {
                    u = u.max(add(o, self.pair_ns)?);
                }
            }
            Policy::TwoGap => {
                if let Some(l) = self.last {
                    u = u.max(add(l, self.adjacent_ns)?);
                }
                if let Some(o) = self.older {
                    u = u.max(add(o, self.pair_ns)?);
                }
            }
        }
        Ok(u)
    }

    /// Records a dispatch that really happened at `actual_ns`. Validates first, then shifts the history once.
    pub fn commit(&mut self, arrival_ns: u64, actual_ns: u64) -> Result<(), GateError> {
        let e = self.earliest(arrival_ns)?;
        if actual_ns < e {
            return Err(GateError::EarlyCommit);
        }
        if let Some(l) = self.last {
            if actual_ns < l {
                return Err(GateError::CommitDecreased);
            }
        }
        self.older = self.last;
        self.last = Some(actual_ns);
        self.last_arrival = Some(arrival_ns);
        Ok(())
    }

    /// After a fenced restart with no trusted history: behave as if two grants happened at `now_ns`, a quiet period of
    /// one pair gap for K and T (half of it for S) before the next grant. Never fail-open.
    pub fn fence(&mut self, now_ns: u64) {
        self.older = Some(now_ns);
        self.last = Some(now_ns);
        self.last_arrival = None;
    }
}

/// Release times for a whole ordered stream, each granted at its earliest instant.
pub fn schedule(
    policy: Policy,
    pair_ns: u64,
    adjacent_ns: u64,
    eligible: &[u64],
) -> Result<Vec<u64>, GateError> {
    let mut g = Gate::new(policy, pair_ns, adjacent_ns)?;
    let mut out = Vec::with_capacity(eligible.len());
    for &a in eligible {
        let u = g.earliest(a)?;
        g.commit(a, u)?;
        out.push(u);
    }
    Ok(out)
}

/// Eligibility after one serialized issuer: `p_j = max(a_j, p_(j-1)) + service`, eligible at `p_j + hop`.
pub fn issuer(arrivals: &[u64], service_ns: u64, hop_ns: u64) -> Result<Vec<u64>, GateError> {
    let mut p: Option<u64> = None;
    let mut out = Vec::with_capacity(arrivals.len());
    for &a in arrivals {
        let start = p.map_or(a, |x| x.max(a));
        let fin = start.checked_add(service_ns).ok_or(GateError::Overflow)?;
        p = Some(fin);
        out.push(fin.checked_add(hop_ns).ok_or(GateError::Overflow)?);
    }
    Ok(out)
}

/// The two gaps from the reserved disk time of every (state, owner) on the two C0 turns.
pub fn plan(x: &[[u64; 2]]) -> Result<(u64, u64), GateError> {
    let mut pair = 0u64;
    let mut adjacent = 0u64;
    for w in x {
        pair = pair.max(w[0].checked_add(w[1]).ok_or(GateError::Overflow)?);
        adjacent = adjacent.max(w[0].min(w[1]));
    }
    Ok((pair, adjacent))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn worked_fixture() {
        let (g, d) = plan(&[[9, 1], [4, 4]]).unwrap();
        assert_eq!((g, d), (10, 4));
        let zero = [0u64; 6];
        assert_eq!(
            schedule(Policy::TwoGap, g, d, &zero).unwrap(),
            vec![0, 4, 10, 14, 20, 24]
        );
        assert_eq!(
            schedule(Policy::Uniform, g, d, &zero).unwrap(),
            vec![0, 5, 10, 15, 20, 25]
        );
        assert_eq!(
            schedule(Policy::Pair, g, d, &zero).unwrap(),
            vec![0, 0, 10, 10, 20, 20]
        );
        assert_eq!(
            schedule(Policy::Immediate, g, d, &zero).unwrap(),
            vec![0; 6]
        );
    }

    #[test]
    fn refusals_leave_state_unchanged() {
        let mut gate = Gate::new(Policy::TwoGap, 10, 4).unwrap();
        gate.commit(5, 5).unwrap();
        let before = gate.clone();
        assert_eq!(gate.commit(4, 20), Err(GateError::ArrivalDecreased));
        assert_eq!(gate.commit(6, 8), Err(GateError::EarlyCommit));
        assert_eq!(gate, before);
        assert_eq!(
            Gate::new(Policy::TwoGap, 10, 6).unwrap_err(),
            GateError::ImpossibleGaps
        );
        assert_eq!(
            Gate::new(Policy::Uniform, 0, 0).unwrap_err(),
            GateError::ImpossibleGaps
        );
        let mut big = Gate::new(Policy::Pair, u64::MAX, 0).unwrap();
        big.commit(1, 1).unwrap();
        big.commit(1, 1).unwrap();
        assert_eq!(big.earliest(1), Err(GateError::Overflow));
    }

    #[test]
    fn late_commit_spaces_from_the_actual_instant() {
        let mut gate = Gate::new(Policy::TwoGap, 10, 4).unwrap();
        gate.commit(0, 0).unwrap();
        gate.commit(0, 100).unwrap(); // a 100 ns stall
        assert_eq!(gate.earliest(0).unwrap(), 104);
        gate.fence(500);
        assert_eq!(gate.earliest(0).unwrap(), 510);
    }

    #[test]
    fn issuer_is_a_fifo_of_fixed_service() {
        assert_eq!(issuer(&[0, 0, 100], 50, 7).unwrap(), vec![57, 107, 157]);
    }
}
