"""Presentation-only formatting matching the web editor; snapshot data remains unchanged."""
def profile_presentation(block):
    lines=block['content'].splitlines()
    if block['category']!='Personal' or len(lines)<3:
        return [],block['content']
    name,first,last=lines[:3]
    if not (name=='Name: '+block['title'] and first.startswith('First name: ') and last.startswith('Last name: ') and first[12:] and last[11:] and first[12:]+' '+last[11:]==block['title']):
        return [],block['content']
    contacts=[]; body=[]
    for line in lines[3:]:
        prefix=next((p for p in ('Email: ','Phone: ','Location: ','Website: ') if line.startswith(p)),None)
        if prefix: contacts.append(line[len(prefix):])
        else: body.append(line)
    return contacts,'\n'.join(body).strip()
