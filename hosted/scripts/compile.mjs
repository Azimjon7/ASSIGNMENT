import {readFileSync,writeFileSync} from 'node:fs';
const path=n=>new URL('../worker/'+n,import.meta.url);
const page=readFileSync(path('page.html'),'utf8');
const data=page.split('const D=')[1].split(', $=id=>')[0];
JSON.parse(data);
const functions=page.slice(page.indexOf('function rx(s)'),page.indexOf('async function post('));
if(!functions.includes('function infer(raw)')) throw Error("Missing inference code");
writeFileSync(path('index.js'),'const PAGE='+JSON.stringify(page)+';\nconst D='+data+';\n'+functions+readFileSync(path('api.js'),'utf8'));
