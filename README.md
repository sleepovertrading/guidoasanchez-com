# GuidoASanchez.com

Static site for Guido A. Sanchez. No framework, no dependencies beyond Python 3.

## Build

    python3 build.py            # writes dist/ (the real site)
    python3 build.py --preview  # writes preview/ (all pages in one file, for review)

Deploy `dist/`. Build command: `python3 build.py`. Output directory: `dist`.

## Where things live

- `src/pages/*.html`: the four pages (home, books, Queer Mythology, events)
- `src/header.html`, `src/footer.html`, `src/base.html`: shared page frame
- `src/styles.css`: all styling
- `content/events.json`: upcoming and past events. Upcoming events move to "past" automatically once their date has passed, at the next build.
- `content/acclaim.json`: review quotes on the Queer Mythology page
- `static/assets/`: images, fonts, lesson-plan PDFs
- `static/files/`: standalone downloads served at `/files/` (moved from the old files.guidoasanchez.com)

## URLs

Same as the old WordPress site: `/`, `/books/`, `/events/`, `/queermythology/`.
