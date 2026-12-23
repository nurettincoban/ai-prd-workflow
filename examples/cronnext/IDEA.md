A small JavaScript library that takes a cron expression and tells me when it fires next.
nextRun("*/15 9-17 * * 1-5", from) gives a Date. Also a list of the next n.
Five fields only, no seconds. Lists, ranges, steps, and names like MON and JAN.
Time zones matter: people run this for jobs in Europe/Istanbul or America/New_York and daylight saving must not skip or double a daily job.
Bad expressions should throw an error that says which field is wrong.
ESM, no dependencies, Node 22. Node's own test runner. It is a side project, a few evenings, just me.
