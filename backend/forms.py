"""Preserve original widget IDs across inspect and fill, including nested fields."""


def widgets(reader):
    for number, page in enumerate(reader.pages, 1):
        for ref in page.get('/Annots', []) or []:
            widget = ref.get_object()
            if widget.get('/Subtype') != '/Widget':
                continue
            field, ancestors = widget, []
            seen = set()
            while field and id(field) not in seen:
                seen.add(id(field))
                ancestors.append(field)
                field = field['/Parent'] if '/Parent' in field else None
            def inherited(key, default=None):
                return next((item[key] for item in ancestors if key in item), default)
            kind = inherited('/FT')
            flags = int(inherited('/Ff', 0))
            check = kind == '/Btn' and not flags & (1 << 15 | 1 << 16)
            if not check and kind not in ('/Tx', '/Ch'):
                continue
            name = '.'.join(str(item['/T']) for item in reversed(ancestors) if '/T' in item)
            if not name or not hasattr(ref, 'idnum'):
                continue
            value = str(inherited('/V', ''))
            on, choices = None, None
            if check:
                states = widget['/AP']['/N'] if '/AP' in widget and '/N' in widget['/AP'] else {}
                on = next((str(s)[1:] for s in states if s != '/Off'), 'Yes')
                value = value.lstrip('/')
            if kind == '/Ch':
                choices = [str(x[0] if isinstance(x, list) else x) for x in inherited('/Opt', [])]
            yield dict(id=ref.idnum, name=name, page=number, value=value,
                       check=check, on=on, choices=choices)


def fill(reader, writer, edits):
    if not isinstance(edits, dict):
        raise ValueError('Expected a mapping of form fields.')
    changes = {}
    for item in widgets(reader):
        key = str(item['id'])
        if key in edits:
            value = str(edits[key])
            if item['check']:
                value = '/' + (item['on'] if value.lstrip('/') == item['on'] else 'Off')
            changes[item['name']] = value
    if changes:
        writer.update_page_form_field_values(None, changes, auto_regenerate=False)
