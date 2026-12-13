/**
 * In-process sliding-window limiter. Limits reset on restart and are not shared
 * between replicas; use Redis or another shared store for multi-instance use.
 */
import type { Request, Response, NextFunction } from 'express'
interface RateBucket { totalRequests: number; minuteRequests: number[]; dayRequests: number[] }
function readLimit(name: string, fallback: number, allowZero = false): number {
  const raw = process.env[name]
  if (raw === undefined || raw.trim() === '') return fallback
  const n = Number(raw)
  return Number.isSafeInteger(n) && n >= (allowZero ? 0 : 1) ? n : fallback
}
const TOTAL_LIMIT = readLimit('RATE_LIMIT_TOTAL', 5, true)
const MINUTE_LIMIT = readLimit('RATE_LIMIT_PER_MINUTE', 60)
const DAY_LIMIT = readLimit('RATE_LIMIT_PER_DAY', 1000)
const MINUTE_MS = 60_000, DAY_MS = 86_400_000, MAX_BUCKETS = 10_000
const buckets = new Map<string, RateBucket>()
const cleanupTimer = setInterval(() => {
  const now = Date.now()
  for (const bucket of buckets.values()) {
    bucket.minuteRequests = bucket.minuteRequests.filter(t => now - t < MINUTE_MS)
    bucket.dayRequests = bucket.dayRequests.filter(t => now - t < DAY_MS)
  }
}, 10 * 60 * 1000)
cleanupTimer.unref?.()
export function rateLimit(req: Request, res: Response, next: NextFunction): void {
  const keyId = (req as any).apiKeyId as string | undefined
  if (!keyId) { res.status(401).json({ error: 'Authentication is required before rate limiting' }); return }
  const now = Date.now()
  let bucket = buckets.get(keyId)
  if (!bucket) {
    if (buckets.size >= MAX_BUCKETS) { res.status(503).json({ error: 'Rate limiter capacity reached; try again later' }); return }
    bucket = { totalRequests: 0, minuteRequests: [], dayRequests: [] }; buckets.set(keyId, bucket)
  }
  bucket.minuteRequests = bucket.minuteRequests.filter(t => now - t < MINUTE_MS)
  bucket.dayRequests = bucket.dayRequests.filter(t => now - t < DAY_MS)
  if (TOTAL_LIMIT > 0 && bucket.totalRequests >= TOTAL_LIMIT) {
    res.setHeader('Retry-After', '86400')
    res.status(429).json({ error: 'Request limit reached for this API key', limit: TOTAL_LIMIT, used: bucket.totalRequests, remaining: 0 }); return
  }
  if (bucket.minuteRequests.length >= MINUTE_LIMIT) {
    const retry = Math.max(1, Math.ceil((bucket.minuteRequests[0] + MINUTE_MS - now) / 1000))
    res.setHeader('Retry-After', String(retry))
    res.status(429).json({ error: 'Rate limit exceeded (per-minute)', limit: MINUTE_LIMIT, window: '1 minute', retry_after_seconds: retry }); return
  }
  if (bucket.dayRequests.length >= DAY_LIMIT) {
    const retry = Math.max(1, Math.ceil((bucket.dayRequests[0] + DAY_MS - now) / 1000))
    res.setHeader('Retry-After', String(retry))
    res.status(429).json({ error: 'Rate limit exceeded (daily)', limit: DAY_LIMIT, window: '24 hours', retry_after_seconds: retry }); return
  }
  bucket.totalRequests++; bucket.minuteRequests.push(now); bucket.dayRequests.push(now)
  res.setHeader('X-RateLimit-Limit-Total', TOTAL_LIMIT > 0 ? TOTAL_LIMIT : 'unlimited')
  res.setHeader('X-RateLimit-Remaining-Total', TOTAL_LIMIT > 0 ? TOTAL_LIMIT - bucket.totalRequests : 'unlimited')
  res.setHeader('X-RateLimit-Limit-Minute', MINUTE_LIMIT)
  res.setHeader('X-RateLimit-Remaining-Minute', MINUTE_LIMIT - bucket.minuteRequests.length)
  res.setHeader('X-RateLimit-Limit-Day', DAY_LIMIT)
  res.setHeader('X-RateLimit-Remaining-Day', DAY_LIMIT - bucket.dayRequests.length)
  next()
}
