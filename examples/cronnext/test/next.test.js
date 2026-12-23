import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextRun, nextRuns } from 'cronnext';

const at = (iso) => new Date(iso);
const iso = (date) => date.toISOString().replace('.000Z', 'Z');
const run = (expression, from) => iso(nextRun(expression, at(from)));
const range = (first, last, step = 1) =>
  Array.from({ length: Math.floor((last - first) / step) + 1 }, (_, i) => first + i * step);

/** nextRun that fails, instead of looping for ever, when the result does not advance. */
function step(expression, after) {
  const next = nextRun(expression, after);
  assert.ok(next > after, `${expression} did not advance past ${after.toISOString()}`);
  return next;
}

/** Distinct values one field takes over every run in a span. */
function seen(expression, from, until, read) {
  const values = new Set();
  let date = at(from);
  while ((date = step(expression, date)) < at(until)) values.add(read(date));
  return [...values].sort((a, b) => a - b);
}
const minutes = (field) => seen(`${field} * * * *`, '2025-12-31T23:59:00Z', '2026-01-01T01:00:00Z', (d) => d.getUTCMinutes());
const weekdays = (field) => seen(`0 0 * * ${field}`, '2026-01-01T00:00:00Z', '2026-02-01T00:00:00Z', (d) => d.getUTCDay());

test('RFC-001#1 first match strictly after from', () => {
  const expression = '*/15 9-17 * * 1-5';
  assert.equal(run(expression, '2026-03-06T17:45:00Z'), '2026-03-09T09:00:00Z');
  assert.equal(run(expression, '2026-03-06T17:44:59.999Z'), '2026-03-06T17:45:00Z');
  assert.equal(run('* * * * *', '2026-03-06T12:00:00.500Z'), '2026-03-06T12:01:00Z');
  assert.equal(run('* * * * *', '1969-12-31T23:58:30Z'), '1969-12-31T23:59:00Z');
  assert.equal(run('0 0 1 1 *', '0050-06-01T00:00:00Z'), '0051-01-01T00:00:00Z');
});

test('RFC-001#2 values, ranges and lists', () => {
  assert.deepEqual(minutes('7'), [7]);
  assert.deepEqual(minutes('3-6'), [3, 4, 5, 6]);
  assert.deepEqual(minutes('1,10-12,40'), [1, 10, 11, 12, 40]);
  assert.deepEqual(minutes('*'), range(0, 59));
});

test('RFC-001#3 steps', () => {
  assert.deepEqual(minutes('*/15'), [0, 15, 30, 45]);
  assert.deepEqual(minutes('10-20/5'), [10, 15, 20]);
  assert.deepEqual(minutes('5/20'), [5, 25, 45]);
  assert.deepEqual(minutes('*/90'), [0]);
  assert.deepEqual(minutes('7-9/100'), [7]);
  assert.deepEqual(weekdays('1/2'), [0, 1, 3, 5]);
});

test('RFC-001#4 names', () => {
  assert.deepEqual(weekdays('MON-FRI'), [1, 2, 3, 4, 5]);
  assert.deepEqual(weekdays('Mon,wed'), [1, 3]);
  const months = (field) => seen(`0 0 1 ${field} *`, '2025-12-31T00:00:00Z', '2027-01-01T00:00:00Z', (d) => d.getUTCMonth() + 1);
  assert.deepEqual(months('jan'), [1]);
  assert.deepEqual(months('JAN-DEC/3'), [1, 4, 7, 10]);
});

test('RFC-001#5 Sunday is 0 and 7', () => {
  for (const field of ['0', '7', 'SUN']) assert.deepEqual(weekdays(field), [0]);
  assert.deepEqual(weekdays('5-7'), [0, 5, 6]);
});

test('RFC-001#6 restricted day fields match either', () => {
  // April 2026: the 13th is a Monday; Fridays are the 3rd, 10th, 17th and 24th.
  const days = nextRuns('0 0 13 4 FRI', at('2026-04-01T00:00:00Z'), 5).map((d) => d.getUTCDate());
  assert.deepEqual(days, [3, 10, 13, 17, 24]);
});

test('RFC-001#7 a day field beginning with * makes both apply', () => {
  for (const date of nextRuns('0 0 */2 * MON', at('2026-01-01T00:00:00Z'), 20)) {
    assert.equal(date.getUTCDay(), 1);
    assert.equal(date.getUTCDate() % 2, 1);
  }
  assert.equal(run('0 0 13 * *', '2026-04-01T00:00:00Z'), '2026-04-13T00:00:00Z');
  assert.equal(run('0 0 * * FRI', '2026-04-10T00:00:00Z'), '2026-04-17T00:00:00Z');
});

test('RFC-001#8 blanks between and around fields', () => {
  assert.equal(run(' \t30\t\t9  *   * * ', '2026-01-01T00:00:00Z'), '2026-01-01T09:30:00Z');
});

test('RFC-001#12 rare dates', () => {
  assert.equal(run('0 0 29 2 *', '2097-01-01T00:00:00Z'), '2104-02-29T00:00:00Z');
});

test('RFC-001#13 nextRuns', () => {
  const from = at('2026-01-01T00:00:00Z');
  assert.deepEqual(nextRuns('0 12 * * *', from, 0), []);
  assert.equal(nextRuns('0 12 * * *', from, 1).length, 1);
  const runs = nextRuns('*/7 3 * * *', from, 30);
  assert.equal(runs.length, 30);
  runs.forEach((date, i) => assert.deepEqual(date, nextRun('*/7 3 * * *', i ? runs[i - 1] : from)));
  assert.deepEqual(nextRuns('* * * * *', from, 3).map(iso), ['2026-01-01T00:01:00Z', '2026-01-01T00:02:00Z', '2026-01-01T00:03:00Z']);
});

test('RFC-001#14 from must be a valid Date', () => {
  for (const from of [new Date('x'), '2026-01-01', undefined, 0]) {
    for (const call of [() => nextRun('* * * * *', from), () => nextRuns('* * * * *', from, 1)]) {
      assert.throws(call, { name: 'TypeError', message: /from/ });
    }
  }
});

test('RFC-001#15 n must be a whole number of zero or more', () => {
  for (const n of [-1, 1.5, NaN, '3', Infinity, undefined]) {
    assert.throws(() => nextRuns('* * * * *', at('2026-01-01T00:00:00Z'), n), { name: 'RangeError', message: /\bn\b/ });
  }
});

test('RFC-001#16 from is not changed', () => {
  const from = at('2026-01-01T00:00:30.250Z');
  const before = from.getTime();
  nextRun('0 0 1 6 *', from);
  nextRuns('0 0 1 6 *', from, 3);
  assert.equal(from.getTime(), before);
});

test('G-1 agrees with a minute-by-minute check over two years', () => {
  const all = (first, last) => new Set(range(first, last));
  const set = (...values) => new Set(values);
  const cases = [
    ['*/15 9-17 * * 1-5', set(0, 15, 30, 45), all(9, 17), all(1, 31), all(1, 12), all(1, 5), 'and'],
    ['7 */5 1,15 * *', set(7), set(0, 5, 10, 15, 20), set(1, 15), all(1, 12), all(0, 6), 'and'],
    ['0 0 31 * *', set(0), set(0), set(31), all(1, 12), all(0, 6), 'and'],
    ['59 23 28-31 FEB,APR SUN', set(59), set(23), all(28, 31), set(2, 4), set(0), 'or'],
    ['30 4 */10 */5 */3', set(30), set(4), set(1, 11, 21, 31), set(1, 6, 11), set(0, 3, 6), 'and'],
  ];
  const start = Date.parse('2027-01-01T00:00:00Z');
  const end = Date.parse('2029-01-01T00:00:00Z');
  for (const [expression, mm, hh, dom, month, dow, mode] of cases) {
    const expected = [];
    for (let t = start + 60_000; t < end; t += 60_000) {
      const d = new Date(t);
      const a = dom.has(d.getUTCDate());
      const b = dow.has(d.getUTCDay());
      if (mm.has(d.getUTCMinutes()) && hh.has(d.getUTCHours()) && month.has(d.getUTCMonth() + 1) && (mode === 'or' ? a || b : a && b)) {
        expected.push(t);
      }
    }
    const actual = [];
    for (let d = step(expression, new Date(start)); d.getTime() < end; d = step(expression, d)) actual.push(d.getTime());
    assert.deepEqual(actual, expected, expression);
  }
});
