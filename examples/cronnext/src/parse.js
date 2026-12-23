const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const WEEKDAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];

const FIELDS = [
  { field: 'minute', min: 0, max: 59 },
  { field: 'hour', min: 0, max: 23 },
  { field: 'dayOfMonth', min: 1, max: 31 },
  { field: 'month', min: 1, max: 12, names: MONTHS },
  { field: 'dayOfWeek', min: 0, max: 7, names: WEEKDAYS },
];

/** Longest length of each month, January first. February counts its leap day. */
const MONTH_LENGTHS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

const ITEM = /^(\*|[A-Za-z0-9]+)(?:-([A-Za-z0-9]+))?(?:\/([0-9]+))?$/;

function fail(field, message) {
  throw Object.assign(new Error(`Invalid ${field}: ${message}`), { field });
}

function parseValue(token, { field, min, max, names }) {
  if (/^[0-9]+$/.test(token)) {
    const value = Number(token);
    if (value < min || value > max) fail(field, `${token} is not between ${min} and ${max}`);
    return value;
  }
  const index = names ? names.indexOf(token.toUpperCase()) : -1;
  if (index < 0) fail(field, `"${token}" is not a value of this field`);
  return index + min;
}

function parseField(text, spec) {
  const values = new Set();
  for (const item of text.split(',')) {
    const match = ITEM.exec(item);
    if (!match || (match[1] === '*' && match[2] !== undefined)) {
      fail(spec.field, `cannot read "${item}"`);
    }
    const [, first, last, stepText] = match;
    const step = stepText === undefined ? 1 : Number(stepText);
    if (step < 1) fail(spec.field, `step in "${item}" must be positive`);

    let start = spec.min;
    let end = spec.max;
    if (first !== '*') {
      start = parseValue(first, spec);
      if (last !== undefined) end = parseValue(last, spec);
      else if (stepText === undefined) end = start;
    }
    if (start > end) fail(spec.field, `range "${item}" ends before it starts`);

    for (let value = start; value <= end; value += step) values.add(value);
  }
  return values;
}

/** Turns a five-field expression into the set of values each field allows. */
export function parse(expression) {
  if (typeof expression !== 'string') fail('expression', 'it must be a string');
  const parts = expression.split(/[ \t]+/).filter(Boolean);
  if (parts.length !== 5) fail('expression', `expected 5 fields, got ${parts.length}`);

  const [minute, hour, dayOfMonth, month, dayOfWeek] = parts.map((part, i) => parseField(part, FIELDS[i]));
  if (dayOfWeek.delete(7)) dayOfWeek.add(0);

  const parsed = {
    minute,
    hour,
    dayOfMonth,
    month,
    dayOfWeek,
    hourStar: parts[1].startsWith('*'),
    dayOfMonthStar: parts[2].startsWith('*'),
    dayOfWeekStar: parts[4].startsWith('*'),
  };

  // When both day fields must match, the date itself has to exist. Every date
  // that exists falls on every weekday sooner or later.
  if (parsed.dayOfMonthStar || parsed.dayOfWeekStar) {
    const earliest = Math.min(...dayOfMonth);
    if (![...month].some((m) => earliest <= MONTH_LENGTHS[m - 1])) {
      fail('dayOfMonth', 'no selected month has such a day, so this never fires');
    }
  }
  return parsed;
}
