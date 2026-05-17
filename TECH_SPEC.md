# Mayo — Tech Spec

## NCID Protocol

- Plain TCP connection to the configured host and port
- On connect, the server sends recent call history as `CIDLOG:` lines, then live events as `CID:` lines
- Line format: `CID: *DATE*04272026*TIME*1432*LINE*-*NMBR*5551234567*MESG*NONE*NAME*JOHN DOE*`
- Date: `MMDDYYYY`, Time: `HHMM` (24-hour)

## Behavior

- Connects on launch
- Retries automatically every 5 seconds on failure
- Settings are persisted via `UserDefaults`
- Call history is in-memory only; does not persist across launches
