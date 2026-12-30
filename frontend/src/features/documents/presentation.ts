import type { Block } from './studio';

// Only normalize the generated profile format. Never rewrite stored snapshot data.
export function profilePresentation(block: Block) {
  const lines = block.content.split(/\r?\n/);
  const name = lines.find(line => line.startsWith('Name: '))?.slice(6);
  const first = lines.find(line => line.startsWith('First name: '))?.slice(12);
  const last = lines.find(line => line.startsWith('Last name: '))?.slice(11);
  if (block.category !== 'Personal' || name !== block.title || !first || !last || `${first} ${last}` !== name) return { contacts: [], body: block.content };
  // The compatibility block has name, first name, last name at its beginning.
  if (lines[0] !== `Name: ${name}` || lines[1] !== `First name: ${first}` || lines[2] !== `Last name: ${last}`) return { contacts: [], body: block.content };
  const contacts: string[] = [], body: string[] = [];
  for (const line of lines.slice(3)) {
    const prefix = ['Email: ', 'Phone: ', 'Location: ', 'Website: '].find(p => line.startsWith(p));
    if (prefix) contacts.push(line.slice(prefix.length)); else body.push(line);
  }
  return { contacts, body: body.join('\n').trim() };
}
export function resumeText(blocks: Block[]) {
  return blocks.map((block,i) => {
    const p = profilePresentation(block);
    const category=block.category!=='Personal'&&(i===0||blocks[i-1].category!==block.category)?block.category:'';
    const title=block.title===category?'':block.title;
    return [category,title, p.contacts.join(' · '), p.body].filter(Boolean).join('\n');
  }).join('\n\n');
}
