import { Controller, Get, Query } from '@nestjs/common';
import { ApiOperation, ApiPropertyOptional, ApiTags } from '@nestjs/swagger';
import { IsOptional, IsString, Matches, MaxLength } from 'class-validator';
import { CaseloadService } from './caseload.service';

class CaseloadQuery {
  @ApiPropertyOptional({ example: '2026-11' })
  @IsOptional()
  @Matches(/^20\d{2}-(0[1-9]|1[0-2])$/)
  month?: string;

  @ApiPropertyOptional({ example: 'Alta California' })
  @IsOptional()
  @IsString()
  @MaxLength(60)
  center?: string;
}

@ApiTags('caseload')
@Controller('caseload')
export class CaseloadController {
  constructor(private readonly caseload: CaseloadService) {}

  @Get()
  @ApiOperation({ summary: 'List published caseload counts, for the latest month by default' })
  list(@Query() query: CaseloadQuery) {
    return this.caseload.list(query.month, query.center);
  }
}
