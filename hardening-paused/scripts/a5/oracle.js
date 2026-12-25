const ts=require('/opt/node-tools/node_modules/typescript/lib/typescript.js');const fs=require('fs');
const files=fs.readFileSync(process.argv[2],'utf8').split('\n').filter(Boolean);const out=fs.createWriteStream(process.argv[3]);
const [part,parts]=[+process.argv[4],+process.argv[5]];
files.forEach((p,ix)=>{ if(ix%parts!==part)return;
 let src=fs.readFileSync(p,'utf8'); 
 const kind=/\.(js|mjs|cjs|jsx)$/.test(p)?ts.ScriptKind.JSX:/\.tsx$/.test(p)?ts.ScriptKind.TSX:ts.ScriptKind.TS;
 const sf=ts.createSourceFile(p,src,ts.ScriptTarget.Latest,true,kind);
 const refs=[],decls=[],exps=[],methods=[];
 // python splits lines on \n only in extractor (counts '\n')
 const lineOf=pos=>{let n=1;for(let i=src.indexOf('\n');i>=0&&i<pos;i=src.indexOf('\n',i+1))n++;return n};
 const nl=[];for(let i=src.indexOf('\n');i>=0;i=src.indexOf('\n',i+1))nl.push(i);
 const L=pos=>{let lo=0,hi=nl.length;while(lo<hi){const m=(lo+hi)>>1;if(nl[m]<pos)lo=m+1;else hi=m}return lo+1};
 const lit=n=>n&&(ts.isStringLiteral(n)||ts.isNoSubstitutionTemplateLiteral(n));
 const add=n=>{const raw=src.slice(n.getStart()+1,n.end-1);refs.push([raw,L(n.getStart()),raw.includes('\\')])};
 const visit=n=>{
  if((ts.isImportDeclaration(n)||ts.isExportDeclaration(n))&&lit(n.moduleSpecifier))add(n.moduleSpecifier);
  else if(ts.isImportEqualsDeclaration(n)&&ts.isExternalModuleReference(n.moduleReference)&&lit(n.moduleReference.expression))add(n.moduleReference.expression);
  else if(ts.isImportTypeNode(n)&&ts.isLiteralTypeNode(n.argument)&&lit(n.argument.literal))add(n.argument.literal);
  else if(ts.isCallExpression(n)&&(n.expression.kind===ts.SyntaxKind.ImportKeyword||(ts.isIdentifier(n.expression)&&n.expression.text==='require'))&&n.arguments.length&&lit(n.arguments[0]))add(n.arguments[0]);
  ts.forEachChild(n,visit)};
 visit(sf);
 const mod=(n,k)=>(ts.canHaveModifiers(n)&&ts.getModifiers(n)||[]).some(m=>m.kind===k);
 for(const s of sf.statements){
  const ex=mod(s,ts.SyntaxKind.ExportKeyword),df=mod(s,ts.SyntaxKind.DefaultKeyword);
  const nm=(k,n)=>{decls.push([k,n]);if(ex&&!df)exps.push(n)};
  if(df)exps.push('default');
  if(ts.isFunctionDeclaration(s)&&s.name)nm('function',s.name.text);
  else if(ts.isClassDeclaration(s)){ if(s.name){nm('class',s.name.text);
     for(const m of s.members){ if((ts.isMethodDeclaration(m)||ts.isGetAccessor(m)||ts.isSetAccessor(m)||ts.isConstructorDeclaration(m))){ const nn=ts.isConstructorDeclaration(m)?'constructor':(ts.isIdentifier(m.name)||ts.isPrivateIdentifier(m.name))?m.name.text:null; if(nn)methods.push(s.name.text+'.'+nn)}}}}
  else if(ts.isInterfaceDeclaration(s))nm('interface',s.name.text);
  else if(ts.isTypeAliasDeclaration(s))nm('type',s.name.text);
  else if(ts.isEnumDeclaration(s))nm('enum',s.name.text);
  else if(ts.isModuleDeclaration(s)&&ts.isIdentifier(s.name)&&s.name.text!=='global')nm('namespace',s.name.text);
  else if(ts.isVariableStatement(s)){s.declarationList.declarations.forEach((d,i)=>{ if(ts.isIdentifier(d.name)){ if(i===0)nm('variable',d.name.text); else decls.push(['variable+',d.name.text])}})}
  else if(ts.isExportAssignment(s))exps.push('default');
  else if(ts.isExportDeclaration(s)&&s.exportClause){ if(ts.isNamedExports(s.exportClause))s.exportClause.elements.forEach(e=>exps.push(e.name.text));else exps.push(s.exportClause.name.text)}
 }
 out.write(JSON.stringify({p,diag:sf.parseDiagnostics.length,refs,decls,exps,methods})+'\n');
});
out.end();
