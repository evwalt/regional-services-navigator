import { Injectable } from '@nestjs/common';
import { AgentClient } from './agent.client';
import { AnswerCache } from './answer-cache';
import { AnswerDto } from './question.dto';

@Injectable()
export class QuestionsService {
  constructor(private readonly agent: AgentClient, private readonly cache: AnswerCache) {}

  async ask(question: string): Promise<AnswerDto> {
    const key = this.cache.key(question, await this.agent.indexVersion());
    const cached = await this.cache.get(key);
    if (cached) return { ...cached, cached: true };
    const answer = await this.agent.answer(question);
    await this.cache.set(key, answer);
    return { ...answer, cached: false };
  }

  async health() {
    return { status: 'ok', index_version: await this.agent.indexVersion() };
  }
}
