import fitz  # PyMuPDF
import re
from collections import Counter, defaultdict

def extract_outline(pdf_path):
    document = fitz.open(pdf_path)
    title = ""
    outline = []

    font_stats = Counter()
    all_text_elements = []

    for page_num in range(document.page_count):
        page = document[page_num]
        blocks = page.get_text("dict")["blocks"]
        y_groups = defaultdict(list)

        for block in blocks:
            if block['type'] == 0:
                for line in block['lines']:
                    y_pos = round(line['bbox'][1], 0)
                    for span in line['spans']:
                        text = span['text']
                        if text.strip():
                            font_size = round(span['size'], 1)
                            font_stats[font_size] += 1
                            y_groups[y_pos].append({
                                'text': text,
                                'size': font_size,
                                'x': span['bbox'][0],
                                'page': page_num,
                                'bbox': span['bbox']
                            })

        for y_pos, spans in y_groups.items():
            if not spans:
                continue
            spans.sort(key=lambda s: s['x'])

            line_groups = []
            current_group = [spans[0]]
            current_size = spans[0]['size']

            for span in spans[1:]:
                if abs(span['size'] - current_size) < 0.5 and span['x'] - current_group[-1]['bbox'][2] < 50:
                    current_group.append(span)
                else:
                    if current_group:
                        line_groups.append((current_group, current_size))
                    current_group = [span]
                    current_size = span['size']
            if current_group:
                line_groups.append((current_group, current_size))

            for group, avg_size in line_groups:
                text_parts = []
                for i, span in enumerate(group):
                    if i == 0:
                        text_parts.append(span['text'])
                    else:
                        prev_span = group[i - 1]
                        gap = span['x'] - prev_span['bbox'][2]
                        if gap > 5:
                            text_parts.append(' ' + span['text'].lstrip())
                        elif not prev_span['text'].endswith(' ') and not span['text'].startswith(' '):
                            text_parts.append(' ' + span['text'])
                        else:
                            text_parts.append(span['text'])

                reconstructed_text = ''.join(text_parts).strip()
                if reconstructed_text:
                    all_text_elements.append({
                        'text': reconstructed_text,
                        'size': avg_size,
                        'y': y_pos,
                        'page': page_num,
                        'x': group[0]['x']
                    })

    if not all_text_elements:
        return {"title": title, "outline": outline}

    size_frequency = Counter(elem['size'] for elem in all_text_elements)
    unique_sizes = sorted(set(size_frequency), reverse=True)

    display_sizes, heading_sizes = [], []
    if unique_sizes:
        largest_size = unique_sizes[0]
        for size in unique_sizes[:5]:
            if size >= largest_size * 0.8:
                display_sizes.append(size)
            elif size >= largest_size * 0.5:
                heading_sizes.append(size)

    size_to_level = {}
    for size in display_sizes:
        size_to_level[size] = "H1"
    for i, size in enumerate(sorted(heading_sizes, reverse=True)):
        if i < 3:
            size_to_level[size] = ["H2", "H3", "H4"][i]

    # --- Title extraction ---
    first_page_elements = [e for e in all_text_elements if e['page'] == 0]
    display_elements = [e for e in first_page_elements if e['size'] in display_sizes]

    if display_elements:
        display_elements.sort(key=lambda x: (x['y'], -x['size']))
        for elem in display_elements:
            text = elem['text']
            if (len(text.strip()) >= 5 and
                not re.match(r'^\d+\s+[A-Z\s]+$', text) and
                not re.match(r'^[A-Z\s]+,\s*[A-Z]{2}\s+\d+$', text) and
                not re.match(r'^www\.|^http', text.lower()) and
                text.upper() not in ['ADDRESS:', 'RSVP:', 'PHONE:', 'EMAIL:', 'DATE:', 'TIME:']):
                title = text
                break
        else:
            title = display_elements[0]['text']

    # --- Outline extraction ---
    seen_headings = set()
    potential_headings = []

    for elem in all_text_elements:
        text = elem['text']
        font_size = elem['size']
        page_num = elem['page']

        if (len(text.strip()) < 3 or
            re.match(r'^[\d\s\-\(\)\.,]+$', text) or
            re.match(r'^[#\-_=*\s]+$', text) or
            text.upper() in ['ADDRESS:', 'RSVP:', 'PHONE:', 'EMAIL:', 'DATE:', 'TIME:']):
            continue

        numbered_match = re.match(r'^([0-9]+(\.[0-9]+)*)\s+(.+)', text)
        if numbered_match:
            num_prefix = numbered_match.group(1)
            heading_text = numbered_match.group(3).strip()
            if len(heading_text) >= 2:
                level = "H1"
                if num_prefix.count('.') == 1: level = "H2"
                elif num_prefix.count('.') == 2: level = "H3"
                elif num_prefix.count('.') >= 3: level = "H4"
                potential_headings.append({
                    "level": level,
                    "text": text,
                    "page": page_num,
                    "y": elem['y']
                })
                continue

        if font_size in size_to_level:
            if font_size in display_sizes:
                if (len(text.split()) >= 2 or len(text) >= 8 or re.match(r'^[A-Z][a-z]', text)):
                    if not any([
                        re.match(r'^\d+\s+[A-Z\s]+$', text),
                        re.match(r'^[A-Z\s]+,\s*[A-Z]{2}\s+\d+$', text),
                        re.match(r'^www\.|^http', text.lower()),
                        text.upper() in ['ADDRESS:', 'RSVP:', 'PHONE:', 'EMAIL:', 'DATE:', 'TIME:']
                    ]):
                        potential_headings.append({
                            "level": size_to_level[font_size],
                            "text": text,
                            "page": page_num,
                            "y": elem['y']
                        })
            else:
                potential_headings.append({
                    "level": size_to_level[font_size],
                    "text": text,
                    "page": page_num,
                    "y": elem['y']
                })

    potential_headings.sort(key=lambda x: (x['page'], x['y']))

    for heading in potential_headings:
        key = (heading['text'], heading['level'], heading['page'])
        if key not in seen_headings:
            outline.append({
                "level": heading['level'],
                "text": heading['text'],
                "page": heading['page']
            })
            seen_headings.add(key)

    return {
        "title": title,
        "outline": outline
    }
