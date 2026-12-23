import { nextMatch } from './next.js';
import { parse } from './parse.js';
import { clock, nextInZone } from './zone.js';

function checkFrom(from) {
  if (!(from instanceof Date) || Number.isNaN(from.getTime())) {
    throw new TypeError('from must be a valid Date');
  }
}

// A zone passed bare, as in nextRun(e, from, 'America/New_York'), would otherwise
// be read as no zone and give UTC times without a word.
function zoneOf(options) {
  if (options === undefined) return undefined;
  if (options === null || typeof options !== 'object' || Array.isArray(options)) {
    throw new RangeError('timeZone must be given in an options object, as { timeZone }');
  }
  return options.timeZone;
}

/** The function that finds the next run after a time value. A bad zone throws here. */
function searcher(parsed, timeZone) {
  if (timeZone === undefined) return (after) => nextMatch(parsed, after);
  const zone = clock(timeZone);
  return (after) => nextInZone(parsed, after, zone);
}

/**
 * The first time strictly after `from` at which `expression` fires, with its
 * fields read in `timeZone`, or in UTC without one.
 */
export function nextRun(expression, from, options) {
  const parsed = parse(expression);
  checkFrom(from);
  const next = searcher(parsed, zoneOf(options));
  return new Date(next(from.getTime()));
}

/** The next `n` times after `from` at which `expression` fires, in ascending order. */
export function nextRuns(expression, from, n, options) {
  const parsed = parse(expression);
  checkFrom(from);
  if (!Number.isInteger(n) || n < 0) {
    throw new RangeError('n must be a whole number of zero or more');
  }
  // Built before the loop, so that a bad zone is noticed even when n is 0.
  const next = searcher(parsed, zoneOf(options));
  const runs = [];
  let after = from.getTime();
  for (let i = 0; i < n; i++) {
    after = next(after);
    runs.push(new Date(after));
  }
  return runs;
}
