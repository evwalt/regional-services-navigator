import { Inject, Injectable, Logger, OnModuleDestroy } from '@nestjs/common';
import { createHash } from 'node:crypto';
import Redis from 'ioredis';
import { AgentAnswer } from './question.dto';

export const REDIS = Symbol('REDIS');

export const redisProvider = {
  provide: REDIS,
  useFactory: () => {
    if (!process.env.REDIS_URL) return null;
    const redis = new Redis(process.env.REDIS_URL, { maxRetriesPerRequest: 1, commandTimeout: 500 });
    redis.on('error', (error) => new Logger('Redis').warn(error.message));
    return redis;
  },
};

/** Best effort: when Redis is missing or down, every question goes to the answer service. */
@Injectable()
export class AnswerCache implements OnModuleDestroy {
  private readonly ttl = Number(process.env.CACHE_TTL_SECONDS ?? 86_400);

  constructor(@Inject(REDIS) private readonly redis: Pick<Redis, 'get' | 'set' | 'disconnect'> | null) {}

  /** The index version is part of the key, so answers from an older set of documents are never served. */
  key(question: string, version: string) {
    const normalized = question.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').replace(/[?.!\s]+$/, '');
    return `answer:${version}:${createHash('sha256').update(normalized).digest('hex')}`;
  }

  async get(key: string): Promise<AgentAnswer | null> {
    try {
      const value = await this.redis?.get(key);
      return value ? JSON.parse(value) : null;
    } catch {
      return null;
    }
  }

  async set(key: string, answer: AgentAnswer) {
    if (answer.pii_redacted) return;
    try {
      await this.redis?.set(key, JSON.stringify(answer), 'EX', this.ttl);
    } catch {
      // The answer was already produced, so a failed write only costs a later cache hit.
    }
  }

  onModuleDestroy() {
    this.redis?.disconnect();
  }
}
