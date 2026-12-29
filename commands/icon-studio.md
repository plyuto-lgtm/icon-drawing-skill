---
description: Open the icon studio (old vs new, 1x/2x/4x, x-ray, good/bad and comments) and bring the feedback back
argument-hint: <svg files or folder> [--before old_folder] [--style ...] [--title "..."] | read <feedback.json>
---

Use the icon-drawing skill. Icon studio for: $ARGUMENTS

**Make the studio**
1. Pick the style as in /review-icons. For reworked icons, pass `--before <folder with the old versions>`: an icon is shown beside its old version only when the file changed.
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/scripts/icon.py studio <files> --style <style> [--stroke W] [--before DIR] --title "<set name>" -o studio.html`. Note the session id it prints.
3. Deliver it:
   - **In claude.ai (artifacts available):** publish studio.html as an artifact, then declare its capabilities: a database (`db` with rule path "", read view, write interact) for the votes and `downloads` for the Export button. The votes then come back to you. Tell the user to vote and say "done".
   - **Elsewhere:** give the user the file. They vote, press **Export feedback**, and paste the JSON or attach the downloaded file.

**Read the feedback** (when the user says "done" or sends the export)
- From the artifact: list the database collection `studio`. The document id is `<session>__<icon>`, with fields `verdict` (good|bad|null), `note`, `hash` and `at`.
- From a file: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/scripts/icon.py feedback feedback.json`.
- A vote whose `hash` no longer matches the icon is stale: the icon was redrawn after the vote, so ask again rather than act on it.

**Act on it**
- **Good / better:** freeze the icon (KEEP-1). Never redraw it in a later run.
- **Bad / worse:** fix it from the comment. After two rejections of the same idea, change the idea (IDEA-4).
- **Comments that state a rule:** add them to references/rules.md and as a card line (`ID` WHEN situation → DO action).
- Show the fixes in a new studio with `--before`, so the user compares old and new.
