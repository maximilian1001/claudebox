# Changelog

Versions follow [Semantic Versioning](https://semver.org). Before 1.0, a new middle number may also change existing behavior.

## 0.2.1 - 2026-12-24

### Fixed
- Pausing a chat while Claude is working now really asks first. The check looked at the terminal title, which does not change during work.

## 0.2.0 - 2026-12-24

### Added
- Start and pause chats with one click in the list. If Claude is working right now, pausing asks first.
- Paused chats open read-only and show their history. A button in the middle resumes them.
- Releases with version numbers and this changelog. The version is shown at the bottom of the list.

### Changed
- Chats without a name of their own now get their title from Claude, based on the first message, in claudebox and in the Claude app. Before, a fixed name with date and time prevented that.
- The list shows only the title, state and project of a chat. Branch and Remote Control moved to its menu.
- States have simpler symbols: a filled dot runs, a ring is paused, a triangle is an error.

## 0.1.0 - 2026-12-23

First version: parallel Claude Code sessions in the browser, for phone and desktop, with Remote Control, Git worktrees, a set of development tools and optional Docker-in-Docker.
