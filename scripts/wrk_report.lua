-- Calistirilacagi Makine: Client1 (wrk -s /opt/a19-tests/wrk_report.lua)
-- Amac: wrk HdrHistogram'indan GERCEK p50/p95/p99 degerlerini ve hata sayilarini makine-okunur bicimde yazdirmak.
-- wrk latency birimi mikrosaniyedir; burada milisaniyeye cevrilir.
done = function(summary, latency, requests)
  io.write(string.format(
    "A19STATS mean_ms=%.3f p50_ms=%.3f p95_ms=%.3f p99_ms=%.3f max_ms=%.3f requests=%d duration_us=%d\n",
    latency.mean / 1000.0,
    latency:percentile(50) / 1000.0,
    latency:percentile(95) / 1000.0,
    latency:percentile(99) / 1000.0,
    latency.max / 1000.0,
    summary.requests,
    summary.duration))
  io.write(string.format(
    "A19ERRORS connect=%d read=%d write=%d status=%d timeout=%d\n",
    summary.errors.connect, summary.errors.read, summary.errors.write,
    summary.errors.status, summary.errors.timeout))
end
