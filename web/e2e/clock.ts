/** The fixture's last run is at 06:00 UTC that day. The test servers (SOCIALMGR_FAKE_NOW) and the
 * browser (fixtures.ts) both start their clocks a few hours later, so the specs see the same world
 * whatever the real date: experiments still running, a day-sized gap before a run from the browser. */
export const FIXTURE_UNTIL = "2026-11-25T06:00:00+00:00";
export const FAKE_NOW = "2026-11-25T12:00:00+00:00";
