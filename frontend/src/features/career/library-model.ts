import {display,sub,labels,type Data,type Row} from './fields';

export type LegacyBlock={id:number;title:string;category:string;content:string};
export type LibraryData={profile:Data|null;records:Record<string,Row[]>};
export const activeCategories=['profile','experiences','educations','skill-groups','projects','certifications','languages','answers','legacy'] as const;
export type Category=typeof activeCategories[number]|'archived';
export type LibraryFilter=Category|'all';
export const categories:Category[]=[...activeCategories,'archived'];
export const categoryLabels:Record<LibraryFilter,string>={all:'All records',profile:'Personal',experiences:'Experience',educations:'Education','skill-groups':'Skill groups',projects:'Projects',certifications:'Certifications',languages:'Languages',answers:'Answers',legacy:'Needs review',archived:'Archived'};
export type LibraryItem={key:string;kind:string;blockId:number|null;data:Data;title:string;subtitle:string;preview:string;search:string};

function item(kind:string,data:Data,skills:Row[]=[]):LibraryItem {
  const groupSkills=kind==='skill-groups'?skills.filter(s=>s.group_id===data.id):[];
  const unstructured=['legacy','answers','original'].includes(kind);
  const subtitle=unstructured?String(data.category||'Reusable text'):kind==='skill-groups'?`${groupSkills.length} ${groupSkills.length===1?'skill':'skills'}`:kind==='projects'?[data.role,data.status,[data.start_date,data.status==='ongoing'?'Present':data.end_date].filter(Boolean).join(' – ')].filter(Boolean).join(' · '):sub(data);
  const preview=unstructured?String(data.content||''):kind==='skill-groups'?groupSkills.map(s=>s.name).join(' · '):String(data.short_description||data.description||data.summary||'');
  const title=unstructured?String(data.title||'Untitled'):display(data);
  const blockId=kind==='legacy'||kind==='answers'?data.id:data.block_id;
  return {key:`${kind}:${data.id??'profile'}`,kind,blockId:kind!=='archived'&&typeof blockId==='number'?blockId:null,data,title,subtitle,preview,search:[title,subtitle,preview,JSON.stringify(data),...groupSkills.map(s=>String(s.name))].join(' ').toLocaleLowerCase()};
}
export function libraryGroups(data:LibraryData):Record<Category,LibraryItem[]> {
  const result=Object.fromEntries(categories.map(k=>[k,[] as LibraryItem[]])) as Record<Category,LibraryItem[]>;
  if(data.profile)result.profile.push(item('profile',data.profile));
  result.profile.push(...(data.records.links||[]).map(r=>item('links',r)));
  for(const kind of categories){if(kind==='profile')continue;result[kind]=(data.records[kind]||[]).map(r=>item(kind,r,data.records.skills||[]));}
  return result;
}
export function libraryCounts(groups:Record<Category,LibraryItem[]>):Record<LibraryFilter,number>{
  const counts=Object.fromEntries(categories.map(k=>[k,groups[k].length])) as Record<LibraryFilter,number>;
  counts.all=activeCategories.reduce((n,k)=>n+counts[k],0);
  return counts;
}
export function matchingGroups(groups:Record<Category,LibraryItem[]>,query:string){
  const terms=query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  return Object.fromEntries(categories.map(k=>[k,groups[k].filter(r=>terms.every(t=>r.search.includes(t)))])) as Record<Category,LibraryItem[]>;
}
export function conversionKind(row:Data):string|undefined{return activeCategories.filter(k=>!['legacy','answers'].includes(k)).find(k=>labels[k]===row.category)}
