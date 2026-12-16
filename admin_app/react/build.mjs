import fs from 'node:fs'
import ts from 'typescript'
const src='src', out='../build'
fs.mkdirSync(out,{recursive:true})
for (const [file,name] of [['App.tsx','App.js'],['main.tsx','main.js']]) {
 const input=fs.readFileSync(`${src}/${file}`,'utf8')
 const result=ts.transpileModule(input,{compilerOptions:{target:ts.ScriptTarget.ES2020,module:ts.ModuleKind.ESNext,jsx:ts.JsxEmit.React,jsxFactory:'React.createElement',jsxFragmentFactory:'React.Fragment',importsNotUsedAsValues:ts.ImportsNotUsedAsValues.Remove}})
 fs.writeFileSync(`${out}/${name}`,result.outputText)
}
fs.copyFileSync(`${src}/tailwind.js`,`${out}/tailwind.js`)
fs.copyFileSync('index.html',`${out}/index.html`)
