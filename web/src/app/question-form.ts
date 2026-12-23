import { Component, inject, signal } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { Answer, NavigatorApi } from './navigator-api';

@Component({
  selector: 'nav-question-form',
  imports: [ReactiveFormsModule],
  template: `
    <h2>Ask a question</h2>
    <form (submit)="submit($event)">
      <label for="question">Your question</label>
      <p id="hint" class="hint">Leave out names, birthdates, and other personal details.</p>
      <textarea id="question" rows="3" maxlength="500" [formControl]="question"
        [attr.aria-describedby]="invalid() ? 'hint question-error' : 'hint'" [attr.aria-invalid]="invalid()"></textarea>
      @if (invalid()) {
        <p id="question-error" class="error">Enter a question of at least 3 characters.</p>
      }
      <button type="submit" [attr.aria-disabled]="loading()">Get an answer</button>
    </form>
    <div role="status">
      @if (loading()) {
        <p>Searching the public documents. This can take up to a minute.</p>
      }
      @if (failed()) {
        <p class="error">The answer service is unavailable. Try again in a few minutes.</p>
      }
      @if (answer(); as result) {
        <h3>{{ headings[result.status] }}</h3>
        <p>{{ result.answer }}</p>
        @if (result.pii_redacted) {
          <p class="hint">Personal details were removed before your question was processed.</p>
        }
      }
    </div>
    @if (answer()?.citations?.length) {
      <h3>Sources</h3>
      <ol>
        @for (citation of answer()!.citations; track citation.marker) {
          <li>
            <details>
              <summary>{{ citation.title }}{{ citation.page ? ', page ' + citation.page : '' }}</summary>
              <blockquote>{{ citation.quote }}</blockquote>
              <a [href]="citation.url">Open {{ citation.title }}</a>
            </details>
          </li>
        }
      </ol>
    }
  `,
})
export class QuestionForm {
  private readonly api = inject(NavigatorApi);
  readonly question = new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.pattern(/\S.*\S.*\S/s)] });
  readonly answer = signal<Answer | null>(null);
  readonly loading = signal(false);
  readonly failed = signal(false);
  readonly invalid = signal(false);
  readonly headings = { answered: 'Answer', refused: 'No answer found', needs_detail: 'More detail needed' };

  submit(event: Event) {
    event.preventDefault();
    if (this.loading()) return;
    this.invalid.set(this.question.invalid);
    if (this.question.invalid) return;
    this.answer.set(null);
    this.failed.set(false);
    this.loading.set(true);
    this.api.ask(this.question.value.trim()).subscribe({
      next: (answer) => { this.answer.set(answer); this.loading.set(false); },
      error: () => { this.failed.set(true); this.loading.set(false); },
    });
  }
}
