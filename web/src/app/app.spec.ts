import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import axe from 'axe-core';
import { App } from './app';

const caseload = [
  { month: '2026-11', regional_center: 'Test North', status: 'Active', low: 1234, high: 1234, suppressed: false },
  { month: '2026-11', regional_center: 'Test North', status: 'State operated', low: 1, high: 10, suppressed: true },
];
const answered = {
  status: 'answered', answer: 'There is no charge. [1]', pii_redacted: false,
  citations: [{ marker: 1, title: 'Eligibility', url: 'https://example.org/', page: 3, quote: 'There is no charge' }],
};

describe('App', () => {
  let fixture: ComponentFixture<App>;
  let http: HttpTestingController;
  let page: HTMLElement;

  beforeEach(async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    fixture = TestBed.createComponent(App);
    http = TestBed.inject(HttpTestingController);
    page = fixture.nativeElement;
    document.body.append(page);
    document.documentElement.lang = 'en';
    document.title = 'Regional Services Navigator';
    http.expectOne('/api/caseload').flush(caseload);
    await fixture.whenStable();
  });
  afterEach(() => page.remove());

  async function ask(question: string) {
    const box = page.querySelector('textarea')!;
    box.value = question;
    box.dispatchEvent(new Event('input'));
    page.querySelector<HTMLButtonElement>('button')!.click();
    await fixture.whenStable();
  }

  async function violations() {
    // jsdom does no layout, so color contrast is checked in a browser instead.
    const result = await axe.run(page, { rules: { 'color-contrast': { enabled: false } } });
    return result.violations.map((violation) => violation.id);
  }

  it('shows suppressed counts as a range', async () => {
    const cells = [...page.querySelectorAll('td')].map((cell) => cell.textContent!.trim());
    expect(cells).toEqual(['1,234', '1 to 10']);
    expect(await violations()).toEqual([]);
  });

  it('shows an answer with its quoted source', async () => {
    await ask('Is there a charge?');
    http.expectOne('/api/questions').flush(answered);
    await fixture.whenStable();
    expect(page.querySelector('[role=status]')!.textContent).toContain('There is no charge. [1]');
    expect(page.querySelector('summary')!.textContent).toContain('Eligibility, page 3');
    expect(page.querySelector('blockquote')!.textContent).toBe('There is no charge');
    expect(await violations()).toEqual([]);
  });

  it('explains a refusal and a failure', async () => {
    await ask('What is the weather?');
    http.expectOne('/api/questions').flush({ status: 'refused', answer: 'I could not find an answer.', citations: [], pii_redacted: false });
    await fixture.whenStable();
    expect(page.textContent).toContain('No answer found');
    await ask('What is the weather?');
    http.expectOne('/api/questions').flush('', { status: 503, statusText: 'Unavailable' });
    await fixture.whenStable();
    expect(page.textContent).toContain('The answer service is unavailable');
    expect(await violations()).toEqual([]);
  });

  it('asks for a question before sending anything', async () => {
    await ask('  ');
    http.expectNone('/api/questions');
    expect(page.querySelector('textarea')!.getAttribute('aria-invalid')).toBe('true');
    expect(await violations()).toEqual([]);
  });
});
