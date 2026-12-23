import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { CaseloadRow, NavigatorApi } from './navigator-api';

@Component({
  selector: 'nav-caseload-table',
  imports: [DecimalPipe],
  template: `
    <h2>Caseload by regional center</h2>
    @if (failed()) {
      <p role="status" class="error">Caseload data is unavailable.</p>
    } @else if (table(); as data) {
      <div class="scroll" role="region" aria-labelledby="caseload-caption" tabindex="0">
        <table>
          <caption id="caseload-caption">Published counts for {{ data.month }}. Counts from 1 to 10 are published as a range.</caption>
          <thead>
            <tr>
              <th scope="col">Regional center</th>
              @for (status of data.statuses; track status) { <th scope="col">{{ status }}</th> }
            </tr>
          </thead>
          <tbody>
            @for (center of data.centers; track center.name) {
              <tr>
                <th scope="row">{{ center.name }}</th>
                @for (cell of center.cells; track $index) {
                  <td>{{ !cell ? 'Not reported' : cell.suppressed ? '1 to 10' : (cell.low | number) }}</td>
                }
              </tr>
            }
          </tbody>
        </table>
      </div>
    }
  `,
})
export class CaseloadTable {
  private readonly rows = signal<CaseloadRow[]>([]);
  readonly failed = signal(false);
  readonly table = computed(() => {
    const rows = this.rows();
    if (!rows.length) return null;
    const statuses = [...new Set(rows.map((row) => row.status))];
    const names = [...new Set(rows.map((row) => row.regional_center))];
    const centers = names.map((name) => ({
      name,
      cells: statuses.map((status) => rows.find((row) => row.regional_center === name && row.status === status)),
    }));
    return { month: rows[0].month, statuses, centers };
  });

  constructor() {
    inject(NavigatorApi).caseload().subscribe({ next: (rows) => this.rows.set(rows), error: () => this.failed.set(true) });
  }
}
