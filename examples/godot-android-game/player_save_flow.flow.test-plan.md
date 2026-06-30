# Flowmark Test Plan

## start Android game session

Target: `start_android_session`

### Main Path

- loads player save
- restores player state

### Branch Cases

- has no saved game
  - yes: returns
  - no: restores player state
