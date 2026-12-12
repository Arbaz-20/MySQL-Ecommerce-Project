"""Build the project guide: Markdown -> HTML (pandoc) -> PDF (Chrome headless).

    python docs/build-guide.py

Sources (so the guide cannot drift from the project):
  * README.md                      - setup, running, load order, relationships, sample queries, troubleshooting
  * <Folder>/README.md             - one chapter per table / notebook
  * <Folder>/<Folder>.sql          - the exact CREATE TABLE statements
  * docs/ERD-overview.svg, ERD.svg - diagrams

Outputs in docs/: Ecommerce-Database-Guide.md / .html / .pdf
Two passes: the first PDF is read back to find the page of every heading, and
the second pass prints those page numbers in the index.
"""
import datetime
import os
import re
import subprocess
import sys
import zlib

DOCS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DOCS)
NAME = 'Ecommerce-Database-Guide'
MD, HTML, PDF = (os.path.join(DOCS, NAME + ext) for ext in ('.md', '.html', '.pdf'))
TEMPLATE = os.path.join(DOCS, '_guide-template.html')
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as f:
        return f.read()


# ----------------------------------------------------------------- markdown helpers
def section(md, heading):
    """Body of a heading (without the heading line), up to the next heading of the same or higher level."""
    level = len(heading) - len(heading.lstrip('#'))
    lines, out, inside, fence = md.split('\n'), [], False, False
    for line in lines:
        if line.startswith('```'):
            fence = not fence
        if not fence and re.match(r'#{1,%d} ' % level, line):
            if inside:
                break
            inside = line.strip() == heading
            continue
        if inside:
            out.append(line)
    if not out:
        sys.exit(f'section not found: {heading}')
    return '\n'.join(out).strip()


def clean(md, shift=0):
    """Plain-text relative links, drop horizontal rules, shift heading levels by `shift`."""
    md = re.sub(r'\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)', '', md)            # linked images
    md = re.sub(r'\[([^\]]+)\]\((?!https?:)[^)]+\)', r'\1', md)         # relative links -> text
    out, fence = [], False
    for line in md.split('\n'):
        if line.startswith('```'):
            fence = not fence
        if not fence and line.strip() == '---':
            continue
        if not fence and shift and re.match(r'#{2,6} ', line):
            line = '#' * shift + line if shift > 0 else line[-shift:]
        out.append(line)
    return '\n'.join(out).strip()


def folder_readme(folder):
    md = read(folder, 'README.md')
    md = md.split('\n', 1)[1]                    # drop the "# Title" line; the chapter supplies it
    return clean(md)


def create_statements(folder):
    sql = read(folder, folder + '.sql')
    cells = sql.split('\n\n')
    stmts = []
    for c in cells:
        body = re.sub(r'^-- Q\d+\n', '', c)
        if re.match(r'(CREATE TABLE|ALTER TABLE)', body, re.I):
            stmts.append(body)
    return stmts


# ----------------------------------------------------------------- content
readme = read('README.md')

TABLE_CHAPTERS = [
    # folder, chapter title, one-line purpose, relationships (parent -> child, FK, on delete)
    ('UsersTable', 'Users',
     'Everyone who uses the store: customers, admins, vendors and support staff. Every other table points back here.',
     [('users → products', 'products.vendor_id', 'SET NULL'),
      ('users → carts', 'carts.user_id', 'CASCADE'),
      ('users → orders', 'orders.user_id', 'RESTRICT'),
      ('users → wishlists', 'wishlists.user_id', 'CASCADE')]),
    ('ProductTable', 'Products',
     'The catalog: what is for sale, at what price, and which vendor sells it.',
     [('users → products', 'products.vendor_id', 'SET NULL'),
      ('products → cart_items', 'cart_items.product_id', 'CASCADE'),
      ('products → order_items', 'order_items.product_id', 'SET NULL'),
      ('products → wishlists', 'wishlists.product_id', 'CASCADE'),
      ('products → inventory', 'inventory.product_id', 'CASCADE')]),
    ('CartTable', 'Carts and Cart Items',
     'A shopping cart per user, with one row per product in it. A user can have only one active cart.',
     [('users → carts', 'carts.user_id', 'CASCADE'),
      ('carts → cart_items', 'cart_items.cart_id', 'CASCADE'),
      ('products → cart_items', 'cart_items.product_id', 'CASCADE'),
      ('carts ↔ orders', 'carts.converted_order_id / orders.cart_id', 'SET NULL')]),
    ('OrderTable', 'Orders and Order Items',
     'A placed order and its lines. Prices, names and addresses are copied in, so history never changes.',
     [('users → orders', 'orders.user_id', 'RESTRICT'),
      ('carts ↔ orders', 'orders.cart_id / carts.converted_order_id', 'SET NULL'),
      ('orders → order_items', 'order_items.order_id', 'CASCADE'),
      ('products → order_items', 'order_items.product_id', 'SET NULL')]),
    ('WarehouseTable', 'Warehouses',
     'Places where stock is kept. The notebook is still a placeholder.',
     [('warehouses → inventory', 'inventory.warehouse_id', 'CASCADE')]),
    ('InventoryTable', 'Inventory',
     'How many of each product each warehouse holds: the many-to-many bridge between products and warehouses.',
     [('products → inventory', 'inventory.product_id', 'CASCADE'),
      ('warehouses → inventory', 'inventory.warehouse_id', 'CASCADE')]),
    ('WishlistTable', 'Wishlists',
     '"Save for later": the many-to-many bridge between users and products.',
     [('users → wishlists', 'wishlists.user_id', 'CASCADE'),
      ('products → wishlists', 'wishlists.product_id', 'CASCADE')]),
]


def table_chapter(folder, title, purpose, rels):
    parts = [f'# {title}', '', f'<p class="lead">{purpose}</p>', '']
    parts += ['## Relationships', '', '| Link | Foreign key | On delete |', '|---|---|---|']
    parts += [f'| {a} | `{b}` | `{c}` |' for a, b, c in rels]
    parts += ['', folder_readme(folder), '']
    stmts = create_statements(folder)
    if stmts:
        parts += ['## Complete table definition', '',
                  f'Copied from `{folder}/{folder}.sql`.', '']
        for s in stmts:
            parts += ['```sql', s, '```', '']
    return '\n'.join(parts)


chapters = []

chapters.append(f"""# Introduction

<p class="lead">This guide walks through the whole MySQL e-commerce project from an empty
server to a working database with 9 tables, about 4,000 rows of seed data, and
around 200 practice queries.</p>

## What the project is

The project models the tables almost every online store needs: **users**, **products**,
**carts** and their items, **orders** and their items, **warehouses**, **inventory** and
**wishlists**. It is written in MySQL 8 and uses UUID primary keys, foreign keys with
explicit delete rules, `ENUM` status columns, generated columns, `CHECK` constraints,
`JSON` columns, indexes, views and transactions.

Every table has its own folder with:

- a **notebook**, `<Name>.sql`, that you open in VS Code with the SQL Notebook extension
  and run one cell at a time;
- a **README.md** that explains each query in the notebook by its `-- Q<n>` number.

This guide collects all of that into one document.

## How to read this guide

1. **Setup** and **Running the notebooks** get MySQL and VS Code ready.
2. **Load order** shows which notebook to run first, because foreign keys need their parent table.
3. **The schema at a glance** shows how the tables connect.
4. **One chapter per table** follows, each on a new page. It covers what the table is for, its
   relationships, its columns, a query-by-query walkthrough of its notebook, and its complete
   `CREATE TABLE` statement.
5. The last chapters cover the **index notebook**, **sample queries**, **resetting**,
   **troubleshooting** and a **glossary**.

## The project at a glance

{clean(section(readme, '## What is in this project'))}
""")

setup_steps = re.sub(r'(?m)^(## )\d+\. ', r'\1',
                     clean(section(readme, '## Setup: from zero to a running database'), shift=-1))
chapters.append(f"""# Setup

## Prerequisites

{clean(section(readme, '## Prerequisites'))}

{setup_steps}
""")

chapters.append(f"""# Running the notebooks

{clean(section(readme, '## How to run the notebooks'))}

## How the .sql files are structured

{clean(section(readme, '## How the .sql files are structured'))}
""")

chapters.append(f"""# Load order

{clean(section(readme, '## Recommended load order'))}
""")

rel = section(readme, '## Entity relationships')
chapters.append(f"""# The schema at a glance

The diagram shows the nine tables and how they connect. Read `||--o{{` as
**one to many**: one user, many orders. Read `|o--o|` as **zero-or-one to zero-or-one**: a
cart and the order it became are linked only after checkout.

<figure class="diagram"><img src="ERD-overview.svg" alt="Relationship overview"></figure>

## Cardinalities

{clean(section(rel, '### Cardinalities at a glance'))}

## Full ERD

The next page shows the full entity-relationship diagram with **every column** of every table.
It is a vector image, so zoom in on the PDF to read it. The same diagram is in
`docs/ERD.svg` and `docs/ERD.png`, and its source is `docs/ERD.mmd`.

<div class="full-erd"><img src="ERD.svg" alt="Full ERD with every column"></div>
""")

for t in TABLE_CHAPTERS:
    chapters.append(table_chapter(*t))

chapters.append(f"""# Indexes notebook

<p class="lead">The `index` notebook looks at the indexes on `users`, checks how MySQL runs a
search with `EXPLAIN ANALYZE`, and adds two more indexes.</p>

{folder_readme('index')}
""")

chapters.append(f"""# Sample queries

{clean(section(readme, '## Sample queries you can try'))}
""")

chapters.append(f"""# Resetting and troubleshooting

## Resetting the database

{clean(section(readme, '## Resetting the database'))}

## Troubleshooting

{clean(section(readme, '## Troubleshooting'))}
""")

chapters.append("""# Glossary

| Term | Meaning in this project |
|---|---|
| **Primary key (PK)** | The column that uniquely identifies a row. Every table here uses `id CHAR(36)` holding a UUID. |
| **UUID** | A 36-character random id such as `33447f82-4021-4de9-ab17-8834b5367a5c`. `DEFAULT (UUID())` makes MySQL create one. |
| **Foreign key (FK)** | A column that must match a primary key in another table, e.g. `orders.user_id → users.id`. |
| **ON DELETE CASCADE** | Deleting the parent row deletes the child rows too (deleting a cart deletes its items). |
| **ON DELETE SET NULL** | Deleting the parent sets the child's FK column to `NULL` (deleting a product keeps old order lines). |
| **ON DELETE RESTRICT** | Deleting the parent is refused while child rows exist (a user with orders cannot be deleted). |
| **Unique key (UK)** | No two rows may share the value, e.g. `users.email`, or a pair such as `(cart_id, product_id)`. |
| **ENUM** | A column that only accepts the listed values, e.g. `status ENUM('active','inactive',...)`. |
| **Generated column** | A column MySQL computes from other columns, e.g. `line_total = unit_price * quantity`. Never insert into it. |
| **CHECK constraint** | A rule every row must pass, e.g. `quantity > 0`. |
| **Soft delete** | Marking a row deleted with `deleted_at = NOW()` instead of removing it. |
| **Bridge table** | A table that links two others many-to-many: `inventory`, `wishlists`, `cart_items`, `order_items`. |
| **Snapshot column** | A copy of a value at a point in time, e.g. `order_items.product_name`, so later edits don't change history. |
| **Index** | A sorted lookup structure that lets MySQL find rows without reading the whole table. |
| **Covering index** | An index that holds every column a query needs, so the table rows are never read. |
| **EXPLAIN / EXPLAIN ANALYZE** | Shows how MySQL plans to run a query; `ANALYZE` actually runs it and reports timings. |
| **View** | A saved query you can select from like a table. It stores no data. |
| **Transaction** | A group of statements that are saved together (`COMMIT`) or undone together (`ROLLBACK`). |
| **Window function** | An aggregate such as `SUM(...) OVER ()` that adds a total to every row without grouping them. |
| **SQL Notebook** | The VS Code extension that opens a `.sql` file as cells you run one at a time. |
""")

markdown = '\n\n'.join(chapters) + '\n'

# ----------------------------------------------------------------- stylesheet + template
STYLE = r"""
@page { size: A4; margin: 16mm 14mm 18mm 14mm;
        @bottom-center { content: counter(page); font: 11pt 'Segoe UI', Calibri, Arial, sans-serif; color: #5b6b78; } }
@page cover { margin: 0; @bottom-center { content: none; } }
html { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 14pt; line-height: 1.5; color: #1d2731; }
body { margin: 0; }
p, li { orphans: 3; widows: 3; }
.lead { font-size: 15pt; color: #34495e; }
h1, h2, h3, h4 { color: #0b3d5c; line-height: 1.25; break-after: avoid; page-break-after: avoid; }
h1 { font-size: 24pt; border-bottom: 2.5px solid #0b3d5c; padding-bottom: 6px; margin: 0 0 14px; break-before: page; page-break-before: always; }
h2 { font-size: 18pt; margin: 26px 0 10px; }
h3 { font-size: 15pt; margin: 20px 0 8px; }
h4 { font-size: 14pt; margin: 16px 0 6px; }
h3 .header-section-number, h4 .header-section-number { display: none; }
.header-section-number { color: #5b8db8; margin-right: 10px; }
code { font-family: Consolas, 'Courier New', monospace; font-size: 12pt; background: #f1f4f7; padding: 1px 4px; border-radius: 3px; }
pre { background: #f6f8fa; border: 1px solid #d5dde5; border-left: 4px solid #0b3d5c; border-radius: 4px; padding: 10px 12px;
      white-space: pre-wrap; word-break: break-word; break-inside: avoid; page-break-inside: avoid; }
pre code { font-size: 11.5pt; background: none; padding: 0; line-height: 1.4; }
table { border-collapse: collapse; width: 100%; font-size: 12pt; margin: 10px 0 16px; }
th, td { border: 1px solid #b9c6d2; padding: 6px 8px; vertical-align: top; text-align: left; }
th { background: #e8eef3; }
td code, th code, li code, p code { overflow-wrap: break-word; }
pre.long { break-inside: auto; page-break-inside: auto; }
p:has(+ pre), p:has(+ div.sourceCode), p:has(+ table) { break-after: avoid; page-break-after: avoid; }
tr { break-inside: avoid; page-break-inside: avoid; }
blockquote { margin: 14px 0; padding: 8px 14px; background: #fff8e6; border-left: 4px solid #e0a800; }
blockquote p { margin: 6px 0; }
a { color: #0b5c8c; text-decoration: none; }
img { max-width: 100%; }
figure.diagram { margin: 16px 0; text-align: center; break-inside: avoid; }
figure.diagram img { width: 100%; border: 1px solid #d5dde5; border-radius: 4px; padding: 8px; box-sizing: border-box; }
.full-erd { break-before: page; page-break-before: always; text-align: center; }
.full-erd img { width: 100%; max-height: 255mm; object-fit: contain; }

/* cover */
.cover { page: cover; height: 297mm; box-sizing: border-box; padding: 0; position: relative;
         background: linear-gradient(160deg, #0b3d5c 0%, #12557f 55%, #1d6fa3 100%); color: #fff; overflow: hidden; }
.cover .band { position: absolute; left: 0; right: 0; bottom: 0; height: 92mm; background: #f4f7fa; }
.cover .inner { position: absolute; left: 22mm; right: 22mm; top: 48mm; }
.cover .tag { font-size: 13pt; letter-spacing: 3px; text-transform: uppercase; color: #a9d2f0; }
.cover h1.title { font-size: 40pt; color: #fff; border: none; margin: 10px 0 14px; padding: 0; break-before: auto; page-break-before: auto; line-height: 1.12; }
.cover .subtitle { font-size: 19pt; color: #dcebf7; max-width: 150mm; }
.cover .chips { margin-top: 26px; }
.cover .chip { display: inline-block; font-size: 12.5pt; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.35);
               padding: 5px 12px; border-radius: 16px; margin: 0 8px 8px 0; }
.cover .meta { position: absolute; left: 22mm; right: 22mm; bottom: 24mm; color: #34495e; font-size: 13pt; }
.cover .meta table { font-size: 13pt; width: auto; margin: 0; }
.cover .meta td { border: none; padding: 3px 18px 3px 0; }
.cover .meta td:first-child { color: #5b6b78; }

/* index */
nav#TOC { break-before: page; page-break-before: always; }
nav#TOC h1 { break-before: auto; page-break-before: auto; }
nav#TOC ul { list-style: none; padding-left: 0; margin: 0; }
nav#TOC > ul > li { margin-top: 8px; font-weight: 600; font-size: 14.5pt; }
nav#TOC > ul > li > ul > li { font-weight: 400; font-size: 13pt; margin-top: 0; padding-left: 26px; line-height: 1.38; }
nav#TOC a { color: #1d2731; display: flex; align-items: baseline; }
nav#TOC a .t { flex: 0 1 auto; }
nav#TOC a .dots { flex: 1 1 auto; border-bottom: 1.5px dotted #9aa9b6; margin: 0 6px; transform: translateY(-4px); }
nav#TOC a .pg { flex: 0 0 auto; color: #0b3d5c; }
nav#TOC .toc-section-number { display: inline-block; min-width: 34px; color: #5b8db8; }
"""

today = datetime.date.today().strftime('%B %Y')
COVER = f"""<section class="cover">
  <div class="inner">
    <div class="tag">MySQL 8 · Project guide</div>
    <h1 class="title">E-Commerce Database<br>Complete Guide</h1>
    <div class="subtitle">Every table, every notebook and every query of the MySQL e-commerce project, from an empty server to a working database.</div>
    <div class="chips">
      <span class="chip">9 tables</span><span class="chip">8 notebooks</span><span class="chip">~200 queries</span>
      <span class="chip">~4,000 seed rows</span><span class="chip">Full ERD</span>
    </div>
  </div>
  <div class="band"></div>
  <div class="meta"><table>
    <tr><td>Project</td><td>MySql Ecommerce Project</td></tr>
    <tr><td>Database</td><td><code>ecommerce</code> on MySQL Server 8.0+</td></tr>
    <tr><td>Tools</td><td>VS Code + SQL Notebook extension</td></tr>
    <tr><td>Edition</td><td>{today}</td></tr>
  </table></div>
</section>"""

TEMPLATE_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>E-Commerce Database: Complete Guide</title>
<style>$styles$</style></head><body>
$cover$
<nav id="TOC"><h1>Index</h1>
$table-of-contents$
</nav>
$body$
</body></html>"""


def pandoc():
    with open(MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(markdown)
    with open(TEMPLATE, 'w', encoding='utf-8') as f:
        f.write(TEMPLATE_HTML)
    subprocess.run(['pandoc', MD, '-o', HTML, '--standalone', '--toc', '--toc-depth=2', '--number-sections',
                    '--template', TEMPLATE, '--metadata', 'title=E-Commerce Database Guide',
                    '-V', 'styles=' + STYLE, '-V', 'cover=' + COVER,
                    '-f', 'markdown+lists_without_preceding_blankline+pipe_tables+raw_html'],
                   check=True)
    os.remove(TEMPLATE)


def decorate_toc(pages):
    """Wrap TOC link text and add dotted leaders + page numbers."""
    with open(HTML, encoding='utf-8') as f:
        html = f.read()

    def repl(m):
        href, inner = m.group(1), m.group(2)
        pg = pages.get(href.lstrip('#'), '')
        return f'<a href="{href}"><span class="t">{inner}</span><span class="dots"></span><span class="pg">{pg}</span></a>'
    toc_start, toc_end = html.index('<nav id="TOC">'), html.index('</nav>')
    toc = re.sub(r'<a href="(#[^"]+)"[^>]*>(.*?)</a>', repl, html[toc_start:toc_end], flags=re.S)
    html = html[:toc_start] + toc + html[toc_end:]

    # code inside table cells: allow line breaks only after . _ , ( so identifiers don't split mid-word
    def soften(cell):
        return re.sub(r'(<code>)(.*?)(</code>)',
                      lambda m: m.group(1) + re.sub(r'([._,(])(?=[^<\s])', r'\1<wbr>', m.group(2)) + m.group(3),
                      cell.group(0), flags=re.S)
    html = re.sub(r'<td[^>]*>.*?</td>', soften, html, flags=re.S)

    # long code blocks may split across pages; short ones stay together
    def mark_long(m):
        attrs, body = m.group(1), m.group(2)
        if body.count('\n') > 18:
            attrs = (attrs.replace('class="', 'class="long ', 1) if 'class="' in attrs
                     else ' class="long"' + attrs)
        return f'<pre{attrs}>{body}</pre>'
    html = re.sub(r'<pre([^>]*)>(.*?)</pre>', mark_long, html, flags=re.S)
    with open(HTML, 'w', encoding='utf-8') as f:
        f.write(html)


def chrome_pdf():
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    '--generate-pdf-document-outline', '--print-to-pdf=' + PDF,
                    'file:///' + HTML.replace('\\', '/')], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def heading_pages():
    """Map anchor id -> 1-based page number, read from the PDF's named destinations."""
    data = open(PDF, 'rb').read()
    objs = {}
    for m in re.finditer(rb'(\d+) 0 obj(.*?)endobj', data, re.S):
        body = m.group(2)
        sm = re.search(rb'stream\r?\n(.*)\r?\nendstream', body, re.S)
        if sm and b'/FlateDecode' in body:
            try:
                body = body[:sm.start()] + zlib.decompress(sm.group(1))
            except zlib.error:
                pass
        objs[int(m.group(1))] = body
    # page order from the page tree
    def kids(n):
        o = objs[n]
        if re.search(rb'/Type\s*/Page[^s]', o):
            return [n]
        km = re.search(rb'/Kids\s*\[(.*?)\]', o, re.S)
        return [p for k in re.findall(rb'(\d+) 0 R', km.group(1)) for p in kids(int(k))] if km else []
    cat = next(o for o in objs.values() if b'/Type /Catalog' in o or b'/Type/Catalog' in o)
    root_pages = int(re.search(rb'/Pages (\d+) 0 R', cat).group(1))
    order = {n: i + 1 for i, n in enumerate(kids(root_pages))}
    pages = {}
    for o in objs.values():
        for name, ref in re.findall(rb'/([^\s/\[\]()<>]+)\s*\[\s*(\d+) 0 R\s*/XYZ', o):
            if int(ref) in order:
                pages[re.sub(rb'#([0-9A-Fa-f]{2})', lambda x: bytes([int(x.group(1), 16)]), name).decode()] = order[int(ref)]
        for name, ref in re.findall(rb'\(([^)]*)\)\s*\[\s*(\d+) 0 R\s*/XYZ', o):
            if int(ref) in order:
                pages[name.decode('latin-1')] = order[int(ref)]
    return pages, len(order)


if __name__ == '__main__':
    pandoc()
    decorate_toc({})
    chrome_pdf()                         # pass 1: find where each heading landed
    pages, total = heading_pages()
    pandoc()
    decorate_toc(pages)
    chrome_pdf()                         # pass 2: index with page numbers
    print(f'{PDF}\n{total} pages, {len(pages)} headings located')
