import { Injectable, ServiceUnavailableException } from '@nestjs/common';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';

export interface CaseloadRow {
  month: string;
  regional_center: string;
  status: string;
  low: number;
  high: number;
  suppressed: boolean;
}

@Injectable()
export class CaseloadService {
  private rows?: Promise<CaseloadRow[]>;

  async list(month?: string, center?: string) {
    const rows = await (this.rows ??= this.load());
    const selected = month ?? rows.at(-1)?.month;
    return rows.filter((row) => row.month === selected && (!center || row.regional_center.toLowerCase() === center.toLowerCase()));
  }

  private async load(): Promise<CaseloadRow[]> {
    const path = process.env.CASELOAD_PATH ?? resolve(__dirname, '../../../warehouse/out/caseload.json');
    try {
      return JSON.parse(await readFile(path, 'utf8'));
    } catch {
      this.rows = undefined;
      throw new ServiceUnavailableException('Caseload data is unavailable');
    }
  }
}
