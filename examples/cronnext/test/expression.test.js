import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextRun } from 'cronnext';

const from = new Date('2026-01-01T00:00:00Z');
const rejects = (expression, field) =>
  assert.throws(
    () => nextRun(expression, from),
    (error) => error instanceof Error && error.field === field && error.message.includes(field),
    JSON.stringify(expression),
  );

test('RFC-001#9 G-3 a bad value names its field', () => {
  const bad = {
    minute: ['60', '-1', 'MON', '1,,2', ',1', '1,', '*/0', '*/x', '*/1.5', '5-1', '?', '*-5', '1-2-3', '1//2'],
    hour: ['24', 'JAN', '?', '23-0'],
    dayOfMonth: ['0', '32', 'L', '15W'],
    month: ['0', '13', 'MON', 'JANUARY', 'DEC-JAN'],
    dayOfWeek: ['8', 'JAN', 'FRI-MON', 'MON-SUN', '1#2', 'L', '?'],
  };
  Object.entries(bad).forEach(([field, values], position) => {
    for (const value of values) {
      const parts = ['*', '*', '*', '*', '*'];
      parts[position] = value;
      rejects(parts.join(' '), field);
    }
  });
});

test('RFC-001#9 the leftmost bad field is reported', () => {
  rejects('99 99 * * *', 'minute');
  rejects('* * 99 99 *', 'dayOfMonth');
});

test('RFC-001#10 wrong shape names the expression', () => {
  for (const value of ['* * * *', '* * * * * *', '', '   ', '@daily', '* * * *\n*', undefined, null, 5]) {
    rejects(value, 'expression');
  }
});

test('RFC-001#11 dates that never exist are rejected', () => {
  for (const value of ['0 0 30 2 *', '0 0 31 4,6 *', '0 0 30 2 */2', '0 0 31 2,4 *']) {
    rejects(value, 'dayOfMonth');
  }
  for (const value of ['0 0 31 4 MON', '0 0 29 2 *', '0 0 31 4,5 *', '0 0 30 2 MON']) {
    assert.ok(nextRun(value, from) > from, value);
  }
});
