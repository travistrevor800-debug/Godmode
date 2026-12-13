/** API key authentication. Production always requires a configured key. */
import { createHash, timingSafeEqual } from 'crypto'
import type { Request, Response, NextFunction } from 'express'

function configuredKeys(): string[] {
  return (process.env.GODMODE_API_KEYS || process.env.GODMODE_API_KEY || '')
    .split(',').map(value => value.trim()).filter(Boolean)
}
function constantTimeMatch(candidate: string, expected: string): boolean {
  return timingSafeEqual(
    createHash('sha256').update(candidate).digest(),
    createHash('sha256').update(expected).digest(),
  )
}
export function apiKeyAuth(req: Request, res: Response, next: NextFunction): void {
  const keys = configuredKeys()
  if (keys.length === 0) {
    if (process.env.NODE_ENV !== 'production' && process.env.GODMODE_ALLOW_ANONYMOUS === 'true') {
      ;(req as any).apiKeyId = 'anonymous'; next(); return
    }
    res.status(503).json({ error: 'API authentication is not configured', note: 'Set GODMODE_API_KEY or GODMODE_API_KEYS before accepting API traffic.' })
    return
  }
  const header = req.headers.authorization
  if (!header || !header.startsWith('Bearer ')) {
    res.status(401).json({ error: 'Missing or invalid Authorization header. Use: Bearer <your-api-key>' }); return
  }
  const candidate = header.slice(7).trim()
  if (!candidate || !keys.some(key => constantTimeMatch(candidate, key))) {
    res.status(403).json({ error: 'Invalid API key' }); return
  }
  ;(req as any).apiKeyId = createHash('sha256').update(candidate).digest('hex')
  next()
}
