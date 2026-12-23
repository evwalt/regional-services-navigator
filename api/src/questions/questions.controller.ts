import { Body, Controller, Get, HttpCode, Post } from '@nestjs/common';
import { ApiOkResponse, ApiOperation, ApiTags } from '@nestjs/swagger';
import { AnswerDto, QuestionDto } from './question.dto';
import { QuestionsService } from './questions.service';

@ApiTags('questions')
@Controller()
export class QuestionsController {
  constructor(private readonly questions: QuestionsService) {}

  @Post('questions')
  @HttpCode(200)
  @ApiOperation({ summary: 'Answer a question from public documents, with citations' })
  @ApiOkResponse({ type: AnswerDto })
  ask(@Body() body: QuestionDto) {
    return this.questions.ask(body.question);
  }

  @Get('health')
  @ApiOperation({ summary: 'Check that the answer service is reachable' })
  health() {
    return this.questions.health();
  }
}
