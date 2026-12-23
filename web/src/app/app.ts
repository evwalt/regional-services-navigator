import { Component } from '@angular/core';
import { CaseloadTable } from './caseload-table';
import { QuestionForm } from './question-form';

@Component({
  selector: 'nav-root',
  imports: [CaseloadTable, QuestionForm],
  template: `
    <header>
      <h1>Regional Services Navigator</h1>
      <p>Answers about California regional centers, quoted from public documents. This is an independent project, not a government service.</p>
    </header>
    <main>
      <section><nav-question-form /></section>
      <section><nav-caseload-table /></section>
    </main>
  `,
})
export class App {}
