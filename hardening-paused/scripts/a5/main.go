package main

import (
	"bufio"
	"encoding/json"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"strings"
)

type row struct {
	P    string     `json:"p"`
	Err  string     `json:"err"`
	Refs [][2]any   `json:"refs"`
	Dec  [][2]string `json:"decls"`
}

func recv(e ast.Expr) string {
	switch x := e.(type) {
	case *ast.StarExpr:
		return recv(x.X)
	case *ast.ParenExpr:
		return recv(x.X)
	case *ast.IndexExpr:
		return recv(x.X)
	case *ast.IndexListExpr:
		return recv(x.X)
	case *ast.Ident:
		return x.Name
	}
	return "?"
}
func main() {
	f, _ := os.Open(os.Args[1])
	o, _ := os.Create(os.Args[2])
	w := bufio.NewWriter(o)
	enc := json.NewEncoder(w)
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		r := row{P: sc.Text(), Refs: [][2]any{}, Dec: [][2]string{}}
		fs := token.NewFileSet()
		src, _ := os.ReadFile(r.P)
		a, err := parser.ParseFile(fs, r.P, src, parser.SkipObjectResolution)
		if err != nil {
			r.Err = err.Error()
		} else {
			r.Dec = append(r.Dec, [2]string{"package", a.Name.Name})
			for _, i := range a.Imports {
				r.Refs = append(r.Refs, [2]any{strings.Trim(i.Path.Value, "\"`"), fs.PositionFor(i.Path.Pos(), false).Line})
			}
			for _, d := range a.Decls {
				switch x := d.(type) {
				case *ast.FuncDecl:
					if x.Recv != nil && len(x.Recv.List) > 0 {
						r.Dec = append(r.Dec, [2]string{"method", recv(x.Recv.List[0].Type) + "." + x.Name.Name})
					} else {
						r.Dec = append(r.Dec, [2]string{"function", x.Name.Name})
					}
				case *ast.GenDecl:
					if x.Tok == token.TYPE {
						for _, s := range x.Specs {
							r.Dec = append(r.Dec, [2]string{"type", s.(*ast.TypeSpec).Name.Name})
						}
					}
				}
			}
		}
		enc.Encode(r)
	}
	w.Flush()
}
