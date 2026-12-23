import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export interface Citation {
  marker: number;
  title: string;
  url: string;
  page: number | null;
  quote: string;
}

export interface Answer {
  status: 'answered' | 'refused' | 'needs_detail';
  answer: string;
  citations: Citation[];
  pii_redacted: boolean;
}

export interface CaseloadRow {
  month: string;
  regional_center: string;
  status: string;
  low: number;
  high: number;
  suppressed: boolean;
}

@Injectable({ providedIn: 'root' })
export class NavigatorApi {
  private readonly http = inject(HttpClient);

  ask(question: string) {
    return this.http.post<Answer>('/api/questions', { question });
  }

  caseload() {
    return this.http.get<CaseloadRow[]>('/api/caseload');
  }
}
