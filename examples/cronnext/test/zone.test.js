import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { nextRun, nextRuns } from 'cronnext';

const NEW_YORK = 'America/New_York';
const at = (iso) => new Date(iso);
const iso = (date) => date.toISOString().replace('.000Z', 'Z');
const runs = (expression, from, n, timeZone) => nextRuns(expression, at(from), n, { timeZone }).map(iso);
const localDate = (date, timeZone) =>
  new Intl.DateTimeFormat('sv-SE', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(date);
const dayNumber = (text) => Date.parse(`${text}T00:00:00Z`) / 86_400_000;

test('RFC-002#1 fields are read as local time', () => {
  assert.deepEqual(runs('0 9 * * *', '2026-06-01T00:00:00Z', 1, 'Europe/Istanbul'), ['2026-06-01T06:00:00Z']);
  // The weekday is the local one: Monday 00:30 in Istanbul is still Sunday in UTC.
  assert.deepEqual(runs('30 0 * * MON', '2026-06-01T00:00:00Z', 1, 'Europe/Istanbul'), ['2026-06-07T21:30:00Z']);
});

test('RFC-002#2 UTC without a zone, whatever the machine zone is', () => {
  const script = `
    import { nextRuns } from 'cronnext';
    const from = new Date('2026-03-07T12:00:00Z');
    console.log(JSON.stringify([
      nextRuns('30 2 * * *', from, 3),
      nextRuns('30 2 * * *', from, 3, {}),
      nextRuns('30 2 * * *', from, 3, { timeZone: undefined }),
      nextRuns('30 2 * * *', from, 3, { timeZone: 'America/New_York' }),
      nextRuns('0 0 1 6 MON', from, 3),
    ]));`;
  const cwd = fileURLToPath(new URL('..', import.meta.url));
  const outputs = ['UTC', 'America/New_York', 'Pacific/Chatham'].map((TZ) =>
    execFileSync(process.execPath, ['--input-type=module', '-e', script], { cwd, env: { ...process.env, TZ }, encoding: 'utf8' }),
  );
  assert.equal(outputs[1], outputs[0]);
  assert.equal(outputs[2], outputs[0]);
  const [bare, empty, unset, , byDay] = JSON.parse(outputs[0]);
  assert.deepEqual(empty, bare);
  assert.deepEqual(unset, bare);
  assert.equal(bare[0], '2026-03-08T02:30:00.000Z');
  // The day of month, month and weekday are UTC too: 1 June and the Mondays of June.
  assert.deepEqual(byDay, ['2026-06-01T00:00:00.000Z', '2026-06-08T00:00:00.000Z', '2026-06-15T00:00:00.000Z']);
});

test('RFC-002#3 a bad timeZone is rejected', () => {
  const from = at('2026-01-01T00:00:00Z');
  // `['UTC']` would pass for 'UTC' if converted; the last one cannot be converted at all.
  for (const timeZone of ['Mars/Base', 5, '', null, ['UTC'], Object.create(null)]) {
    for (const call of [
      () => nextRun('* * * * *', from, { timeZone }),
      () => nextRuns('* * * * *', from, 1, { timeZone }),
      () => nextRuns('* * * * *', from, 0, { timeZone }),
    ]) {
      assert.throws(call, { name: 'RangeError', message: /timeZone/ });
    }
  }
});

test('RFC-002#4 a removed time runs right after the gap', () => {
  assert.deepEqual(runs('30 2 * * *', '2026-03-07T12:00:00Z', 2, NEW_YORK), ['2026-03-08T07:00:00Z', '2026-03-09T06:30:00Z']);
  assert.deepEqual(runs('30 2 * * *', '2026-03-28T12:00:00Z', 1, 'Europe/Berlin'), ['2026-03-29T01:00:00Z']);
  // The gap takes the end of 28 March: its run happens at 00:00 on the 29th.
  assert.deepEqual(runs('30 23 * * *', '2026-03-28T12:00:00Z', 2, 'America/Nuuk'), ['2026-03-29T01:00:00Z', '2026-03-30T00:30:00Z']);
});

test('RFC-002#5 one run for everything that falls in a gap', () => {
  assert.deepEqual(runs('0,30 2,3 * * *', '2026-03-08T00:00:00Z', 3, NEW_YORK), [
    '2026-03-08T07:00:00Z',
    '2026-03-08T07:30:00Z',
    '2026-03-09T06:00:00Z',
  ]);
});

test('RFC-002#4 RFC-002#5 a removed time at one of several listed hours still runs', () => {
  assert.deepEqual(runs('0 2,14 * * *', '2026-03-08T00:00:00Z', 2, NEW_YORK), ['2026-03-08T07:00:00Z', '2026-03-08T18:00:00Z']);
  assert.deepEqual(runs('0,30 2,14 * * *', '2026-03-08T00:00:00Z', 3, NEW_YORK), [
    '2026-03-08T07:00:00Z',
    '2026-03-08T18:00:00Z',
    '2026-03-08T18:30:00Z',
  ]);
});

test('RFC-002#6 a repeated time at one of several listed hours runs once', () => {
  assert.deepEqual(runs('0 1,13 * * *', '2026-11-01T00:00:00Z', 2, NEW_YORK), ['2026-11-01T05:00:00Z', '2026-11-01T18:00:00Z']);
});

test('RFC-002#6 a repeated time runs the first time only', () => {
  assert.deepEqual(runs('30 1 * * *', '2026-10-31T12:00:00Z', 2, NEW_YORK), ['2026-11-01T05:30:00Z', '2026-11-02T06:30:00Z']);
});

test('RFC-002#7 from inside a repeated hour', () => {
  assert.deepEqual(runs('30 1 * * *', '2026-11-01T06:10:00Z', 1, NEW_YORK), ['2026-11-02T06:30:00Z']);
  assert.deepEqual(runs('30 1 * * *', '2026-11-01T05:10:00Z', 1, NEW_YORK), ['2026-11-01T05:30:00Z']);
});

test('RFC-002#8 a daily job runs once on every date of a year', () => {
  for (const timeZone of [NEW_YORK, 'Europe/Berlin']) {
    for (const expression of ['0 0 * * *', '30 1 * * *', '30 2 * * *', '0 3 * * *', '30 23 * * *']) {
      const dates = nextRuns(expression, at('2025-12-30T00:00:00Z'), 370, { timeZone })
        .map((date) => localDate(date, timeZone))
        .filter((date) => date.startsWith('2026'));
      assert.equal(dates.length, 365, `${expression} ${timeZone}`);
      assert.equal(new Set(dates).size, 365, `${expression} ${timeZone}`);
    }
  }
});

test('RFC-002#9 an elapsed-time job runs in both passes', () => {
  assert.deepEqual(runs('*/30 * * * *', '2026-11-01T05:00:00Z', 4, NEW_YORK), [
    '2026-11-01T05:30:00Z',
    '2026-11-01T06:00:00Z',
    '2026-11-01T06:30:00Z',
    '2026-11-01T07:00:00Z',
  ]);
});

test('RFC-002#9 an hour step over several hours follows elapsed time', () => {
  assert.deepEqual(runs('0 */2 * * *', '2026-10-24T23:00:00Z', 3, 'Europe/Berlin'), [
    '2026-10-25T00:00:00Z',
    '2026-10-25T01:00:00Z',
    '2026-10-25T03:00:00Z',
  ]);
});

test('RFC-002#10 an elapsed-time job gets nothing extra for a removed hour', () => {
  assert.deepEqual(runs('30 * * * *', '2026-03-08T06:00:00Z', 2, NEW_YORK), ['2026-03-08T06:30:00Z', '2026-03-08T07:30:00Z']);
});

test('RFC-002#11 an hour step that selects one hour is fixed-time', () => {
  assert.deepEqual(runs('30 */24 * * *', '2026-10-31T12:00:00Z', 2, 'America/Havana'), [
    '2026-11-01T04:30:00Z',
    '2026-11-02T05:30:00Z',
  ]);
});

test('RFC-002#12 a half-hour gap', () => {
  assert.deepEqual(runs('15 2 * * *', '2026-10-03T00:00:00Z', 1, 'Australia/Lord_Howe'), ['2026-10-03T15:30:00Z']);
});

test('RFC-002#13 past dates use the rules of their time', () => {
  assert.deepEqual(runs('30 3 * * *', '2015-03-28T12:00:00Z', 1, 'Europe/Istanbul'), ['2015-03-29T01:00:00Z']);
});

test('RFC-002#14 options that are not an object are rejected', () => {
  const from = at('2026-01-01T00:00:00Z');
  for (const options of [NEW_YORK, '', 5, true, null, [], () => {}]) {
    for (const call of [
      () => nextRun('0 9 * * *', from, options),
      () => nextRuns('0 9 * * *', from, 1, options),
      () => nextRuns('0 9 * * *', from, 0, options),
    ]) {
      assert.throws(call, { name: 'RangeError', message: /timeZone/ });
    }
  }
});

test('G-2 a gap at midnight gives each due day one run, the removed one on the next date', () => {
  const middle = Date.parse('2026-03-29T01:00:00Z');
  const found = [];
  // Stops an hour short of a day after the gap, before the run of 30 March comes into view.
  for (let from = middle - 86_400_000; from <= middle + 82_800_000; from += 600_000) {
    const next = nextRun('30 23 * * *', new Date(from), { timeZone: 'America/Nuuk' }).getTime();
    assert.ok(next > from, 'did not advance');
    if (next !== found.at(-1)) found.push(next);
  }
  assert.deepEqual(found, ['2026-03-28T01:30:00Z', '2026-03-29T01:00:00Z', '2026-03-30T00:30:00Z'].map((t) => Date.parse(t)));
});

test('G-2 around every transition, from any starting point', () => {
  const transitions = {
    [NEW_YORK]: ['2026-03-08T07:00:00Z', '2026-11-01T06:00:00Z'],
    'Europe/Berlin': ['2026-03-29T01:00:00Z', '2026-10-25T01:00:00Z'],
    'Australia/Lord_Howe': ['2026-04-04T15:00:00Z', '2026-10-03T15:30:00Z'],
  };
  for (const [timeZone, instants] of Object.entries(transitions)) {
    for (const instant of instants) {
      for (const expression of ['0 1 * * *', '45 1 * * *', '30 2 * * *']) {
        const middle = Date.parse(instant);
        const found = [];
        for (let from = middle - 86_400_000; from <= middle + 86_400_000; from += 600_000) {
          const next = nextRun(expression, new Date(from), { timeZone }).getTime();
          assert.ok(next > from, `${expression} ${timeZone} did not advance`);
          if (next !== found.at(-1)) {
            assert.ok(found.length === 0 || next > found.at(-1), `${expression} ${timeZone} went backwards`);
            found.push(next);
          }
        }
        const days = found.map((t) => dayNumber(localDate(t, timeZone)));
        assert.deepEqual(days, days.map((_, i) => days[0] + i), `${expression} ${timeZone} ${instant}`);
      }
    }
  }
});
