# LinkedIn Formatting Skill

Triggered when: formatting content for LinkedIn, converting markdown to LinkedIn post format, calculating character counts for LinkedIn.

## LinkedIn API Constraints
- Max characters: 3000 (Share API)
- No markdown rendering: headers, bold, italic all shown as literal symbols
- Line breaks preserved as-is
- Emojis supported and recommended for visual breaks
- Hashtags: clickable, place at end

## Formatting Rules
Convert markdown draft to LinkedIn format:
- `## Header` → `Header` in ALL CAPS with blank line above/below
- `**bold**` → remove asterisks (LinkedIn doesn't render bold via API)
- `- bullet` → `• bullet` (unicode bullet)
- ` ```code``` ` → preserve with blank lines around, add 💻 prefix
- `---` → blank line (LinkedIn ignores horizontal rules)
- Links: LinkedIn renders URLs, use sparingly (algorithm may suppress)

## Character Budget
| Section | Target chars |
|---------|-------------|
| Hook | ≤ 200 |
| Body | ≤ 2400 |
| Hashtags | ≤ 200 |
| CTA | ≤ 200 |
| **Total** | **≤ 3000** |
