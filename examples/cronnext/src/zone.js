import { nextMatch } from './next.js';

// A "wall time" is what a clock in the zone shows, held as the time value that
// UTC would have for the same reading.

const SECOND = 1000;
// Offsets are sampled this far either side of a time to find the ones in force
// around it. This assumes a zone never changes its clocks twice within three days.
const PROBE = 36 * 3600 * SECOND;

/** An `Intl` formatter for the zone; throws if `timeZone` is not one. */
function formatterFor(timeZone) {
  if (typeof timeZone === 'string') {
    try {
      return new Intl.DateTimeFormat('en-US', {
        timeZone,
        hourCycle: 'h23',
        era: 'short',
        year: 'numeric',
        month: 'numeric',
        day: 'numeric',
        hour: 'numeric',
        minute: 'numeric',
        second: 'numeric',
      });
    } catch (error) {
      if (!(error instanceof RangeError)) throw error;
    }
  }
  // Only a string goes into the message: converting another value can itself throw.
  const given = typeof timeZone === 'string' ? `: ${timeZone}` : ', it is not a string';
  throw new RangeError(`timeZone is not a known time zone${given}`);
}

/** How to read the zone's clock; build it once and reuse it. Throws for a bad zone. */
export function clock(timeZone) {
  const formatter = formatterFor(timeZone);

  /** The wall time shown at `instant`, to the second. */
  function wallTime(instant) {
    const parts = {};
    for (const { type, value } of formatter.formatToParts(instant)) parts[type] = value;
    const year = parts.era.startsWith('B') ? 1 - Number(parts.year) : Number(parts.year);
    const date = new Date(0);
    date.setUTCFullYear(year, parts.month - 1, Number(parts.day));
    date.setUTCHours(Number(parts.hour), Number(parts.minute), Number(parts.second));
    return date.getTime();
  }

  /** How far the zone is ahead of UTC at `instant`. */
  const offset = (instant) => {
    const whole = Math.floor(instant / SECOND) * SECOND;
    return wallTime(whole) - whole;
  };

  /** The instants that show `wall`, earliest first: none, one or two. */
  function instantsAt(wall) {
    const found = new Set();
    for (const near of [wall - PROBE, wall, wall + PROBE]) {
      const instant = wall - offset(near);
      if (wallTime(instant) === wall) found.add(instant);
    }
    return [...found].sort((a, b) => a - b);
  }

  /** The first instant after the gap that swallowed `wall`. */
  function gapEnd(wall) {
    let before = (wall - offset(wall + PROBE)) / SECOND;
    let after = (wall - offset(wall - PROBE)) / SECOND;
    while (after - before > 1) {
      const middle = Math.floor((before + after) / 2);
      if (wallTime(middle * SECOND) > wall) after = middle;
      else before = middle;
    }
    return after * SECOND;
  }

  return { wallTime, offset, instantsAt, gapEnd };
}

/** The first instant strictly after `after` at which `parsed` fires, by the clock of `zone`. */
export function nextInZone(parsed, after, zone) {
  const { wallTime, offset, instantsAt, gapEnd } = zone;
  const followsElapsedTime = parsed.hourStar && parsed.hour.size > 1;

  // If the clock is about to go back, wall times already shown will come again.
  const goesBack = Math.max(0, offset(after) - offset(after + PROBE));
  let wall = wallTime(after) - goesBack - SECOND;
  let best = Infinity;

  for (;;) {
    wall = nextMatch(parsed, wall);
    let instants = instantsAt(wall);
    if (!followsElapsedTime) {
      instants = instants.length ? instants.slice(0, 1) : [gapEnd(wall)];
    }
    // The first instant never decreases as wall time grows, so nothing later can win.
    if (instants[0] >= best) return best;
    for (const instant of instants) {
      if (instant > after && instant < best) best = instant;
    }
  }
}
