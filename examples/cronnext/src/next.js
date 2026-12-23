const MINUTE = 60_000;

function dayMatches(parsed, date) {
  const inMonth = parsed.dayOfMonth.has(date.getUTCDate());
  const inWeek = parsed.dayOfWeek.has(date.getUTCDay());
  return parsed.dayOfMonthStar || parsed.dayOfWeekStar ? inMonth && inWeek : inMonth || inWeek;
}

/**
 * The first time value on a whole minute, strictly after `after`, whose UTC
 * fields match. `parsed` must be able to fire, which parse() guarantees.
 */
export function nextMatch(parsed, after) {
  const date = new Date(Math.floor(after / MINUTE) * MINUTE + MINUTE);
  while (!Number.isNaN(date.getTime())) {
    if (!parsed.month.has(date.getUTCMonth() + 1)) {
      date.setUTCMonth(date.getUTCMonth() + 1, 1);
      date.setUTCHours(0, 0, 0, 0);
    } else if (!dayMatches(parsed, date)) {
      date.setUTCDate(date.getUTCDate() + 1);
      date.setUTCHours(0, 0, 0, 0);
    } else if (!parsed.hour.has(date.getUTCHours())) {
      date.setUTCHours(date.getUTCHours() + 1, 0, 0, 0);
    } else if (!parsed.minute.has(date.getUTCMinutes())) {
      date.setUTCMinutes(date.getUTCMinutes() + 1, 0, 0);
    } else {
      return date.getTime();
    }
  }
  throw new RangeError('The next run is past the last date JavaScript can hold');
}
