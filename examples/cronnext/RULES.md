# cronnext: Rules

A small ESM library with no dependencies that computes when five-field cron expressions fire, in named time zones. These rules apply to every RFC.

## Stack

| Technology | Version | Check |
|---|---|---|
| Node.js | 22 or later | 22.24.0 is installed and listed for the `node` package on npm. Whether the 22 line is still maintained: unverified. |

No packages are used, so there are no package versions to verify.

- **STACK-1**: `package.json` declares `"engines": { "node": ">=22" }`, and code uses no API that Node 22 lacks without a flag (NFR-3).

## Structure

- **ARCH-1**: `package.json` has `"type": "module"`; files use `import` and `export`, never `require` or `module.exports` (NFR-1).
- **ARCH-2**: `package.json` has no `dependencies`, `devDependencies`, `peerDependencies` or `optionalDependencies`, and every import is a relative path or a `node:` module (NFR-2).

## Source

- **SRC-1**: Source never reads the machine's time zone: no local `Date` getters or setters (`getHours`, `setDate` and the like), no `new Date(year, month, ...)`, and every `Intl.DateTimeFormat` gets an explicit `timeZone`.
- **SRC-2**: Every error the library throws on purpose is an `Error` or a subclass, never a string or plain object.
- **SRC-3**: The library writes nothing to the console or the standard streams and never ends the process.
- **SEC-1**: An expression or zone name passed by the caller is never run or compiled: no `eval`, no `Function`, no dynamic `import`.

## Tests

- **TEST-1**: Tests use `node:test` and `node:assert/strict`, and `npm test` runs all of them with `node --test` (NFR-4).
- **TEST-2**: Tests give every instant as an ISO 8601 string with an offset or `Z`, and never depend on the current time or the machine's time zone.

## Open Questions

No assumptions beyond those in PRD.md.
