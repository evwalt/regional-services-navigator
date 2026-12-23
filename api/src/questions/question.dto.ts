import { ApiProperty } from '@nestjs/swagger';
import { Transform } from 'class-transformer';
import { IsString, Length } from 'class-validator';

export class QuestionDto {
  @ApiProperty({ minLength: 3, maxLength: 500, example: 'Which regional center serves Sacramento County?' })
  @Transform(({ value }) => (typeof value === 'string' ? value.trim() : value))
  @IsString()
  @Length(3, 500)
  question!: string;
}

export class CitationDto {
  @ApiProperty() marker!: number;
  @ApiProperty() title!: string;
  @ApiProperty() url!: string;
  @ApiProperty({ type: Number, nullable: true }) page!: number | null;
  @ApiProperty() quote!: string;
}

export class AnswerDto {
  @ApiProperty({ enum: ['answered', 'refused', 'needs_detail'] }) status!: 'answered' | 'refused' | 'needs_detail';
  @ApiProperty() answer!: string;
  @ApiProperty({ type: [CitationDto] }) citations!: CitationDto[];
  @ApiProperty() index_version!: string;
  @ApiProperty() pii_redacted!: boolean;
  @ApiProperty() trace_id!: string;
  @ApiProperty() cached!: boolean;
}

export type AgentAnswer = Omit<AnswerDto, 'cached'>;
