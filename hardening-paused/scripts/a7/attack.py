from h import *; b,p=load('base'),load('proto')
J=[
("lt then stmt","a.js","const x = a <\n  b\nclass C { m() {} }\n"),
("gt operator at eol, class expr","a.js","const x = a >\n  class {}.y\nfunction f() {}\n"),
("gt eol then call in class field","a.ts","class C {\n  ok = this.n >\n    limit(3)\n  run() {}\n}\n"),
("gt eol fields, bare","a.ts","class C {\n  ok = this.n >\n    this.limit(3)\n  run() {}\n}\n"),
("shift eol in field","a.ts","class C {\n  x = a >>\n    shift(3)\n}\n"),
(">= eol","a.ts","class C {\n  x = a >=\n    lim(3)\n}\n"),
("arrow eol","a.ts","class C {\n  h = () =>\n    go(3)\n  k = async (a) =>\n    set(1)\n}\nconst f = () =>\n  function g() {}\n"),
("arrow type eol","a.ts","type F = (a: X<Y>) =>\n  type\nclass D {}\n"),
("!== eol","a.ts","const a = b !==\n  function() {}\nlet c = 1\n"),
("bang prefix eol","a.ts","class C {\n  x = !\n    run(3)\n}\n"),
("bang field","a.ts","class C {\n  a!: Foo\n  b = this.c!\n  run() {}\n}\n"),
("arrow generic tsx","a.tsx","const f = <T,>(x: T) => {\n  return x\n}\nclass K<T> extends L<T> {\n  run() {}\n}\n"),
("jsx top-level text","a.jsx","const a = <div>\n  class Foo is a word\n  function bar\n  type X = 1\n</div>\nfunction real() {}\n"),
("jsx top-level default","a.jsx","export default <App>\n  const y = 1\n</App>\n"),
("jsx in class field","a.jsx","class V {\n  el = <Row>\n    text(3)\n  </Row>\n  run() {}\n}\n"),
("jsx close then decl","a.jsx","const a = <Foo />\nfunction f() {}\nconst b = <p>x</p>\nclass Q {}\n"),
("extends call obj","a.js","class A extends mix({ x() {} }) {\n  run() {}\n}\n"),
("extends cond in parens","a.js","class A extends (q ? B : C) {\n  run() {}\n}\n"),
("extends type args then body","a.ts","class A extends B<{ x(): void }> implements C<D, { y(): void }> {\n  run() {}\n}\n"),
("header literal union/array","a.ts","class A implements B<X | { q(): 1 }, { z(): 2 }[], () => { w(): 3 }> {\n  run() {}\n}\n"),
("header literal in tuple/arg","a.ts","class A implements B<[{ q(): 1 }], keyof { z(): 1 }, readonly { u(): 1 }[]> {\n  run() {}\n}\n"),
("header extends constraint literal","a.ts","class A<T extends { q(): 1 }> {\n  run() {}\n}\n"),
("header two generic constraint","a.ts","class A<T extends { q(): 1 }, K extends keyof T> extends B<T> {\n  run() {}\n}\n"),
("header multiline","a.ts","class A<\n  T extends {\n    q(): 1\n  }\n>\n  extends B\n{\n  run() {}\n}\n"),
("header arrow type","a.ts","class A<T = () => { q(): 1 }> {\n  run() {}\n}\n"),
("header is/infer","a.ts","class A extends B<T extends infer U ? { q(): 1 } : { r(): 1 }> {\n  run() {}\n}\n"),
("of/from functions","a.js","export function of() {}\nexport function from() {}\nexport const of2 = 1\nclass from {}\n"),
("of as noise","a.js","for (const of of xs) {}\nlet from\n = 1\nvar of\n"),
("type from import","a.ts","import type from './x'\nimport type of from './y'\nexport type { of } from './z'\ntype from = 1\n"),
("export type fn","a.ts","export type {\n  A,\n  type B,\n} from './x'\nexport type C = { a: 1 }\n"),
("export type star","a.ts","export type * as N from './x'\nexport type * from './y'\n"),
("a > b eol stmt","a.js","if (x) y = a > b\nfunction f() {}\nz = a >\nb\nfunction g() {}\n"),
("generic call eol","a.ts","const x = foo<Bar>\nconst y = 2\nlet s = new Set<string>\nclass R {}\n"),
("dirs","src/a.ts","import './utils/'\nimport '..'\nimport './b'\nimport '../x.js'\nimport './v1.2/'\nimport './.'\n"),
("dir file ambiguity","src/a/b.ts","import '../'\nimport '..'\n"),("dir q","src/a.ts","import './w/?raw'\nimport './w?x/y'\n"),
]
M=[
("code after closed list","d.md","- a\n\npara\n\n    [no](no.md)\n"),("code in item","d.md","- a\n\n      [no](no.md)\n"),("code after nested","d.md","- a\n  - b\n\n        [no](no.md)\n\n      [y](y.md)\n"),
("rule then code","d.md","* * *\n\n    [no](no.md)\n"),("rule dashes then code","d.md","- - -\n\n    [no](no.md)\n\n- - - -\n\n      [no2](no2.md)\n"),
("code w/ bullet","d.md","para\n\n    - x\n    - [no](no.md)\n"),("code w/ bullet first","d.md","    - [no](no.md)\n"),("code after heading","d.md","# H\n    [no](no.md)\n"),
("lazy para","d.md","para\n    [yes](yes.md)\n"),("code multi","d.md","p\n\n    a\n\n    [no](no.md)\n"),("code after fence","d.md","```\nx\n```\n    [no](no.md)\n"),
("code after table/quote","d.md","> q\n    [lazy](lazy.md)\n\n| a |\n    [t](t.md)\n"),("code after setext","d.md","T\n===\n    [no](no.md)\n"),("code after html comment","d.md","<!-- c -->\n    [no](no.md)\n"),
("fence nested closed","d.md","- a\n    ```md\n    [no](no.md)\n    ```\n[ok](ok.md)\n"),("fence item end","d.md","- ```md\n  [no](no.md)\n\n# H\n"),("fence outdented content","d.md","- a\n  ```\n[no](no.md)\n  ```\n# H\n"),
("fence blank/outdent comment","d.md","1. ```sh\n   # x\n   ```\n\n   [y](y.md)\n2. z\n"),("fence in quote in list","d.md","- > ```\n  > [q](q.md)\n  > ```\n# H\n"),
("top fence w/ list text","d.md","```\n- a\n  - b\n[no](no.md)\n```\n# H\n"),("top fence w/ item dedent","d.md","- a\n\n```\n- x\nfoo [no](no.md)\n```\n# H\n"),
("list marker in fence indents","d.md","- a\n  ```\n  - b\n [no](no.md)\n  ```\n# H\n"),
("heading in item","d.md","- # H1\n- ## H2\n1. ### H3\n# Top\n"),("setext in item","d.md","- a\n  ---\n- b\n  ===\n"),("para dash","d.md","- foo\n---\n# T\n"),("item text then setext","d.md","- a\n\n    text\n---\n"),("item then setext line","d.md","1. Title\n   =====\n"),
("def in list","d.md","- a\n    [r]: r.md\n"),("number para","d.md","The year\n1986. [y](y.md)\n    [z](z.md)\n"),("plus emphasis","d.md","*a* [x](x.md)\n    [lazy](l.md)\n"),
("tab code","d.md","\t[no](no.md)\n"),("tab bullet code","d.md","-\ta\n\n\t\t[no](no.md)\n"),("comment in list","d.md","- a <!--\n[no](no.md)\n-->\n[ok](ok.md)\n"),
("empty items","d.md","-\n\n    [q](q.md)\n"),("front matter list","d.md","---\nx:\n  - a\n---\n    [no](no.md)\n"),
("image alt nested","d.md","[a ![i](i.png) b](t.md) ![z](z.png) [![x][r]](u.md)\n"),("img paren","d.md","[![i](a(1).png)](t.md)\n"),("bang text","d.md","wow![x](x.md) \\![y](y.md)\n"),("img title","d.md",'[![i](i.png "t")](t.md "u")\n'),("footnote","d.md","[a[b]](c.md) [[d]](e.md)\n"),
]
S=[
("case star","a.sh","case $x in\n  a) y=\"$(f a)\" ;;\nesac\ng() {\n:\n}\n"),("paren in dq sub","a.sh",'x="$(echo ")")"\ng() {\n:\n}\n'),("case in dq sub","a.sh",'x="$(case $a in b) echo c ;; esac)"\ng() {\n:\n}\necho "z"\n'),
("comment in dq sub","a.sh",'x="$(\n  # it\'s\n  f\n)"\ng() {\n:\n}\n'),("backtick","a.sh",'x="`echo "it\'s"`"\ng() {\n:\n}\n'),("param","a.sh","x=\"${y:-it's}\"\ng() {\n:\n}\n"),("param unq","a.sh","x=${y#\\'}\ng() {\n:\n}\n"),
("dollar end","a.sh","x=\"a$\"'b'\ng() {\n:\n}\n"),("grep dollar","a.sh","grep 'x$' f; grep \"x$\" 'q'\ng() {\n:\n}\n"),("dollar quote in dq","a.sh","echo \"$'x\"\ng() {\n:\n}\n"),
("arith","a.sh","(( x = 1 << y ))\ng() {\n:\n}\nz=$(( (1<<b) + (c << d) ))\n"),("let shift","a.sh","let x=1<<n\ng() {\n:\n}\n"),("subshell heredoc","a.sh","((a)); cat <<X\nq() {\nX\ng() {\n:\n}\n"),
("(( nested heredoc","a.sh","( (cat <<X\nq() {\nX\n) )\ng() {\n:\n}\n"),("heredoc $((","a.sh","cat <<X$((1))\n"),("quoted source","a.sh",'source "./a.sh"\n. \'./b.sh\'\nif true; then . "$(dirname "$0")/c.sh"; fi\n[ -f x ] && . "x"\n'),
("source at col0","a.sh","source ./a.sh\n"),("source in sub","a.sh",'x="$(. ./a.sh; echo "$y")"\n(. ./b.sh)\n'),("source in sq","a.sh","bash -c 'true; . ./a.sh'\n"),("trap","a.sh","trap 'x; source ./n.sh' EXIT\nbash -c \"cd x && . ./m.sh\"\n"),
("heredoc in sub","a.sh",'x="$(cat <<EOF\nq() {\nit\'s "\nEOF\n)"\ng() {\n:\n}\n'),("heredoc spaced","a.sh","cat << 'A B'\nq() {\nA B\ng() {\n:\n}\n"),("heredoc hyphen tab","a.sh","cat <<-\\X\n\tq() {\n\tX\ng() {\n:\n}\n"),
("crlf","a.sh","cat <<X\r\nq() {\r\nX\r\ng() {\r\n:\r\n}\r\n"),("herestring","a.sh","cat <<<EOF\ng() {\n:\n}\n"),("heredoc num","a.sh","cat <<1\nq() {\n1\n"),("heredoc $w","a.sh","cat <<\"$X\"\nq() {\n$X\ng() {\n:\n}\n"),("comment <<","a.sh","# cat <<EOF\ng() {\n:\n}\n"),
("cont bs","a.sh","x=a\\\n'b'\ng() {\n:\n}\n"),("fn name in quoted ml","a.sh",'echo "x\ng() {" ; h() { :; }\n'),
]
import sys
W=[("item 12","x/.github/workflows/w.yml",s) for s in ("      - run: |\n          x\n        uses: a/b@v1\n","      - |\n        uses: fake/a@v1\n","      -   if: |\n            x\n          uses: a/c@v1\n","    run: |\n      uses: no/no@v1\n    uses: a/d@v1\n","      - run: |\n        uses: odd/odd@v1\n","      - uses: ./\n      - uses: ./.\n      - uses: ./../x\n","key: |\n  - uses: no/no@v1\nother: 1\n")]
SW=[("swift","a.swift",s) for s in ("protocol D: class, E { func a() }\nclass B: C { func q() }\n","protocol D: AnyObject & class { func a() }\n","struct S: P, Q { class func z() {} }\n","enum E { case a: class B {} }\n","let d: [Int: String] = [:], e = 1\nclass F {}\n","switch x { case .a: class L {} \n default: break }\n")]
def f(r): return r[0][:4],[':'.join(x) for x in r[2]],[(x[1],x[2])+((x[3],) if 'src' in str(x[3]) or x[1][:2]=='..' else ()) for x in r[3]]
for g in (J,M,S,W,SW):
    for n,file,t in g:
        a,c=f(run(b,file,t)),f(run(p,file,t))
        print('%-28s'%n,'same' if a==c else 'DIFF', c if a==c else ''); 
        if a!=c: print('      main ',a); print('      proto',c)
