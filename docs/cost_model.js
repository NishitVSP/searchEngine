// The bill of cost_model.py, in JavaScript for docs/calculator.html. Keep the two in step:
// python/calculator.py writes the defaults and prices, and tests the two agree.
function bill(p, k) {
  const m = p.price_mult, lines = [];
  const indexTb = p.replicas * (p.pages * (p.index_bytes * p.lsr_bytes_mult + p.nav_bytes) + p.head_pages * p.head_extra_bytes) / 1e12;
  const cores = p.qps * (1 - p.cache_hit) * p.probe_frac * p.pages * p.ns_per_doc * p.lsr_ns_mult * 1e-9 / p.cpu_util;
  const options = [];
  for (const [hw, [tb, c]] of Object.entries(k.INDEX_HW)) {
    const byDisk = Math.ceil(indexTb / (tb * p.nvme_fill));
    const byCpu = Math.ceil(cores / (c * p.smt_gain));
    let n = Math.max(byDisk, byCpu);
    n += ((-n % p.replicas) + p.replicas) % p.replicas;
    options.push([n * k.PRICE[hw] * m, hw, n, byDisk >= byCpu ? "storage" : "compute"]);
  }
  options.sort((a, b) => a[0] - b[0]);
  const [cost, hw, n0, bound] = options[0];
  lines.push([`Search index, ${p.replicas} replicas (${bound}-bound)`, hw, n0, cost]);
  const textTb = p.pages * (p.text_bytes + p.anchor_bytes) / 1e12;
  let n = Math.ceil(2 * textTb / (k.SX135_TB * p.hdd_fill));
  lines.push(["Page text + link text, 2 copies", "SX135", n, n * k.PRICE.SX135 * m]);
  lines.push(["URL frontier + seen-set", "SX135", 1, k.PRICE.SX135 * m]);
  const newPagesS = p.pages / (p.refresh_days * 86400) + p.head_pages / (p.head_refresh_days * 86400);
  const gbps = newPagesS * p.fetch_overhead * p.fetch_bytes * 8 / 1e9;
  const fetchesS = newPagesS * p.fetch_overhead;
  n = Math.max(Math.ceil(gbps / p.crawler_gbps), Math.ceil(fetchesS / (p.crawler_cores * p.parse_pages_core_s * p.cpu_util)));
  lines.push(["Crawlers", "AX42", n, n * k.PRICE.AX42 * m]);
  n = Math.ceil(newPagesS / p.gpu_docs_s);
  lines.push(["Page encoder GPUs (weights, quality, codes, shard)", "GEX45", n, n * k.PRICE.GEX45 * m]);
  lines.push(["Generative navigational index, serving", "GEX45", p.gr_gpus, p.gr_gpus * k.PRICE.GEX45 * m]);
  lines.push(["Model retraining, rented GPU hours", "GPU", "-", p.training_usd * m]);
  n = Math.ceil(newPagesS / p.builder_docs_s) + 1;
  lines.push(["Index builders (+1 spare)", "AX102", n, n * k.PRICE.AX102 * m]);
  n = Math.ceil(newPagesS * p.links_per_page / p.link_sort_rate);
  lines.push(["Link text: outlinks sorted to their targets", "AX102", n, n * k.PRICE.AX102 * m]);
  n = Math.ceil(p.qps * 0.020 / (16 * p.cpu_util)) + 2;
  lines.push(["Query routers + reranker", "AX102", n, n * k.PRICE.AX102 * m]);
  lines.push(["Staging", "AX102", 1, k.PRICE.AX102 * m]);
  lines.push(["Off-site copy of page text + link text", "B2", "-", textTb * k.B2_PER_TB * m]);
  lines.push(["Monitoring, failover IPs", "cloud", "-", 150 * m]);
  const sub = lines.reduce((s, l) => s + l[3], 0);
  return { lines, total: sub * (1 + p.contingency), sub, indexTb, cores, newPagesS, gbps };
}
if (typeof module !== "undefined") module.exports = { bill };
