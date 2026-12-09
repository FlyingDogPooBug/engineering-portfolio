# Portfolio site

The root index opens the language selector. Both editions link to the same project hierarchy and keep the matching page when switching languages.

Update the source records under content, then run:

    python scripts/build_portfolio.py
    python -m http.server 8000 --directory site
