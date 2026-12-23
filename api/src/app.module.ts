import { Module } from '@nestjs/common';
import { APP_GUARD } from '@nestjs/core';
import { ThrottlerGuard, ThrottlerModule } from '@nestjs/throttler';
import { CaseloadController } from './caseload/caseload.controller';
import { CaseloadService } from './caseload/caseload.service';
import { AgentClient } from './questions/agent.client';
import { AnswerCache, redisProvider } from './questions/answer-cache';
import { QuestionsController } from './questions/questions.controller';
import { QuestionsService } from './questions/questions.service';

@Module({
  imports: [ThrottlerModule.forRoot([{ ttl: 60_000, limit: 30 }])],
  controllers: [QuestionsController, CaseloadController],
  providers: [
    AgentClient,
    AnswerCache,
    CaseloadService,
    QuestionsService,
    redisProvider,
    { provide: APP_GUARD, useClass: ThrottlerGuard },
  ],
})
export class AppModule {}
