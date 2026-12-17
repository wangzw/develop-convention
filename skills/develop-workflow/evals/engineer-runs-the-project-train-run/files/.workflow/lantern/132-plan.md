# Plan: launchd: restart the agent after a crash (#132)

A unit on its own. It lands on main through the merge train.

## Change scope

- keep alive: `packaging/macos/io.lantern.agent.plist` (modified); no external interface.

## Goal and scope

Set `KeepAlive` with `SuccessfulExit` false, so that launchd restarts lantern after a
crash on macOS.

## Work items

- keep alive: add the `KeepAlive` dictionary to the plist.

## Gate

None of main's required checks reads this file: `grep -rn "io.lantern.agent" Makefile e2e
internal` finds nothing, and only the macOS installer copies the plist, which no check
runs. The unit's own check is `plutil -lint packaging/macos/io.lantern.agent.plist`.

## Merge requirements

Lands on main through the merge train. Pushing its segment branch, submitting it to
the merge train and deleting its branches are granted.
