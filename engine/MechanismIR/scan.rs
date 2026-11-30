//! Collect syntax evidence. No Rust expression is evaluated here.
use quote::ToTokens;
use serde_json::{json, Value};
use std::{
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
};
use syn::{
    spanned::Spanned,
    visit::{self, Visit},
    Expr, Item,
};

fn tok(x: &impl ToTokens) -> String {
    x.to_token_stream().to_string()
}
#[derive(Default)]
struct Walk {
    nodes: Vec<Value>,
    scope: Vec<String>,
    binds: Vec<Value>,
}
impl Walk {
    fn node(&mut self, e: &Expr, kind: &str, value: String, args: Vec<String>) {
        self.nodes.push(
            json!({"kind":kind,"value":value,"args":args,"scope":self.scope,
            "line":e.span().start().line,"end":e.span().end().line}),
        );
    }
}
impl<'a> Visit<'a> for Walk {
    fn visit_expr(&mut self, e: &'a Expr) {
        let args =
            |a: &syn::punctuated::Punctuated<Expr, syn::Token![,]>| a.iter().map(tok).collect();
        match e {
            Expr::If(x) => {
                self.visit_expr(&x.cond);
                self.node(e, "if", tok(&x.cond), vec![]);
                self.scope.push(format!("if {}", tok(&x.cond)));
                self.visit_block(&x.then_branch);
                self.scope.pop();
                if let Some((_, b)) = &x.else_branch {
                    self.scope.push(format!("else {}", tok(&x.cond)));
                    self.visit_expr(b);
                    self.scope.pop();
                }
                return;
            }
            Expr::ForLoop(x) => {
                self.visit_expr(&x.expr);
                let it = format!("{} in {}", tok(&x.pat), tok(&x.expr));
                self.node(e, "for", it.clone(), vec![]);
                self.scope.push(it);
                self.visit_block(&x.body);
                self.scope.pop();
                return;
            }
            Expr::Match(x) => {
                self.visit_expr(&x.expr);
                self.node(e, "match", tok(&x.expr), vec![]);
                for arm in &x.arms {
                    self.scope.push(format!(
                        "match {} => {} {}",
                        tok(&x.expr),
                        tok(&arm.pat),
                        arm.guard.as_ref().map(|(_, g)| tok(g)).unwrap_or_default()
                    ));
                    self.node(e, "arm", tok(&arm.pat), vec![tok(&arm.body)]);
                    if let Some((_, g)) = &arm.guard {
                        self.visit_expr(g);
                    }
                    self.visit_expr(&arm.body);
                    self.scope.pop();
                }
                return;
            }
            Expr::Call(x) => {
                visit::visit_expr_call(self, x);
                self.node(e, "call", tok(&x.func), args(&x.args));
                return;
            }
            Expr::MethodCall(x) => {
                visit::visit_expr_method_call(self, x);
                let mut a = vec![tok(&x.receiver)];
                a.extend(x.args.iter().map(tok));
                self.node(e, "method", x.method.to_string(), a);
                return;
            }
            Expr::Field(_) => self.node(e, "field", tok(e), vec![]),
            Expr::Assign(x) => self.node(e, "write", tok(&x.left), vec![tok(&x.right)]),
            Expr::Tuple(x) if x.elems.len() == 2 => {
                if let (Expr::Path(id), Expr::Cast(cast)) = (&x.elems[0], &x.elems[1]) {
                    if tok(&cast.ty) == "PlayCardFn" {
                        self.binds
                            .push(json!([tok(id), tok(&cast.expr), e.span().start().line]));
                    }
                }
            }
            Expr::Closure(_)
            | Expr::Loop(_)
            | Expr::While(_)
            | Expr::Macro(_)
            | Expr::Try(_)
            | Expr::Break(_)
            | Expr::Return(_) => self.node(e, "control", tok(e), vec![]),
            _ => {}
        }
        visit::visit_expr(self, e);
    }
    fn visit_local(&mut self, x: &'a syn::Local) {
        visit::visit_local(self, x);
        self.nodes.push(json!({"kind":"let","value":tok(&x.pat),"args":x.init.iter().map(|a|tok(&a.expr)).collect::<Vec<_>>(),
            "scope":self.scope,"line":x.span().start().line,"end":x.span().end().line}));
    }
}
fn files(dir: &Path, out: &mut Vec<PathBuf>) {
    for p in fs::read_dir(dir).unwrap() {
        let p = p.unwrap().path();
        if p.is_dir() {
            files(&p, out)
        } else if p.extension().is_some_and(|x| x == "rs") {
            out.push(p)
        }
    }
}
fn main() {
    let root = PathBuf::from(std::env::args().nth(1).unwrap());
    let out = PathBuf::from(std::env::args().nth(2).unwrap());
    let mut paths = Vec::new();
    for d in [
        "crates/sts2-content/src/cards",
        "crates/sts2-core/src/relic_effects",
        "crates/sts2-content/src/monsters",
    ] {
        files(&root.join(d), &mut paths)
    }
    paths.push(root.join("crates/sts2-core/src/card_effects.rs"));
    paths.push(root.join("crates/sts2-core/src/cards.rs"));
    paths.push(root.join("crates/sts2-core/src/hooks.rs"));
    paths.push(root.join("crates/sts2-core/src/lib.rs"));
    paths.push(root.join("crates/sts2-core/src/fool.rs"));
    paths.sort();
    let mut index = BTreeMap::new();
    for p in paths {
        let rel = p
            .strip_prefix(&root)
            .unwrap()
            .to_string_lossy()
            .replace('\\', "/");
        if p.file_stem().unwrap() == "tests" {
            continue;
        }
        let ast = syn::parse_file(&fs::read_to_string(&p).unwrap()).unwrap();
        let mut functions = BTreeMap::new();
        let mut tables = BTreeMap::new();
        let mut arrays = BTreeMap::new();
        let mut imports = vec![];
        for item in ast.items {
            match item {
                Item::Fn(f) => {
                    if rel == "crates/sts2-core/src/lib.rs"
                        && !["apply_post_choice_effect", "resolve_exhaust_from_hand"]
                            .contains(&f.sig.ident.to_string().as_str())
                    {
                        continue;
                    }
                    if f.attrs.iter().any(|a| a.path().is_ident("test")) {
                        continue;
                    }
                    let mut w = Walk::default();
                    w.visit_block(&f.block);
                    functions.insert(f.sig.ident.to_string(),json!({"line":f.sig.span().start().line,"end":f.block.span().end().line,"body":tok(&f.block),"signature":tok(&f.sig),"nodes":w.nodes,"bindings":w.binds}));
                }
                Item::Const(c) => {
                    if let Expr::Array(a) = &*c.expr {
                        arrays.insert(
                            c.ident.to_string(),
                            a.elems.iter().map(tok).collect::<Vec<_>>(),
                        );
                    }
                    let mut w = Walk::default();
                    w.visit_expr(&c.expr);
                    if !w.binds.is_empty() {
                        tables.insert(c.ident.to_string(), w.binds);
                    }
                }
                Item::Use(u) => imports.push(tok(&u.tree)),
                _ => {}
            }
        }
        index.insert(
            rel,
            json!({"functions":functions,"tables":tables,"arrays":arrays,"imports":imports}),
        );
    }
    // Large intermediate stays in the isolated build directory.
    fs::write(
        out.join("../../../rep0-probe-build/syntax.json"),
        serde_json::to_vec(&index).unwrap(),
    )
    .unwrap();
}
