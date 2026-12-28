# Changelog

Versions follow [Semantic Versioning](https://semver.org). Before 1.0, a new middle number may also change existing behavior.

## 0.4.0 - 2026-12-28

### Added
- Compact view: one line per chat and project and a narrower list, so that much more fits on the screen. The button at the top of the list switches it, each browser remembers its own choice.
- Projects can be renamed. The history of their chats and the working copies move along, open chats restart.
- Projects can be removed. Before that, claudebox shows what would be lost: uncommitted files, commits that were never pushed, stashes. If there is any, the name of the project has to be typed.
- Adding a repository that is already here asks first, instead of silently making a second copy.

### Changed
- Every project has a menu. It also opens the terminal of the connection to the Claude app, which had an arrow of its own in the list.

## 0.3.0 - 2026-12-24

### Added
- Cloning a repository shows its progress in the project list: step, percent, size and speed. It can be cancelled, and a failed attempt says why and can be repeated.
- Model and effort can be chosen for every new chat. The defaults are Opus and medium, `CLAUDEBOX_DEFAULT_MODEL` and `CLAUDEBOX_DEFAULT_EFFORT` change them.
- A clone that a container restart cuts off starts again by itself.

### Changed
- Cloning runs in the background and no longer stops after ten minutes. Closing the page does not matter.

### Fixed
- New chats no longer start with an unexpected model. Claude Code remembers a `/model` from any chat as the default for all later ones, so claudebox now always passes the model. A changed model stays with its chat, also after pausing.
- A project is only offered for chats when its clone is complete. Before, a chat started too early failed with "needs a first commit".
- The own working copy is no longer offered for projects without a commit, where it cannot work. For such projects, chats started from the Claude app run in the project folder.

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
