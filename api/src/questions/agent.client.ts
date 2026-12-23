import { BadGatewayException, GatewayTimeoutException, Injectable, ServiceUnavailableException } from '@nestjs/common';
import { AgentAnswer } from './question.dto';

const STATUSES = ['answered', 'refused', 'needs_detail'];

@Injectable()
export class AgentClient {
  private readonly base = process.env.AGENT_URL ?? 'http://127.0.0.1:8000';
  private readonly timeout = Number(process.env.AGENT_TIMEOUT_MS ?? 90_000);

  async indexVersion(): Promise<string> {
    const body = await this.request('/health', { signal: AbortSignal.timeout(3_000) });
    if (typeof body.index_version !== 'string') throw new BadGatewayException('Unexpected answer service response');
    return body.index_version;
  }

  async answer(question: string): Promise<AgentAnswer> {
    const body = await this.request('/answer', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ question }),
      signal: AbortSignal.timeout(this.timeout),
    });
    if (!STATUSES.includes(body.status) || typeof body.answer !== 'string' || !Array.isArray(body.citations)) {
      throw new BadGatewayException('Unexpected answer service response');
    }
    return body as AgentAnswer;
  }

  private async request(path: string, init: RequestInit): Promise<any> {
    try {
      const response = await fetch(this.base + path, init);
      if (response.ok) return await response.json();
    } catch (error) {
      if ((error as Error).name === 'TimeoutError') throw new GatewayTimeoutException('The answer service timed out');
    }
    throw new ServiceUnavailableException('The answer service is unavailable');
  }
}
