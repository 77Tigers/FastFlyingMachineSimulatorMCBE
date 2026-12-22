//! What comes after the name of a command.
use std::fmt::Debug;
use std::str::FromStr;

/// Files and numbers in their order, and options by name.
pub struct Options {
    words: Vec<String>,
    named: Vec<(String, String)>,
}

impl Options {
    /// `flags`: the options that stand alone. `values`: those that are followed by something. Any other one is a mistake.
    pub fn read(args: impl IntoIterator<Item = String>, flags: &[&str], values: &[&str]) -> Result<Self, String> {
        let (mut args, mut out) = (args.into_iter(), Options { words: vec![], named: vec![] });
        while let Some(arg) = args.next() {
            if flags.contains(&&arg[..]) {
                out.named.push((arg, String::new()));
            } else if values.contains(&&arg[..]) {
                let value = args.next().ok_or(format!("{arg} needs a value"))?;
                out.named.push((arg, value));
            } else if arg.starts_with("--") || arg == "-o" {
                return Err(format!("there is no option {arg} here, only {}", [flags, values].concat().join(" ")));
            } else {
                out.words.push(arg);
            }
        }
        Ok(out)
    }

    pub fn has(&self, name: &str) -> bool {
        self.named.iter().any(|n| n.0 == name)
    }

    /// Everything that was given for this option.
    pub fn all<'a>(&'a self, name: &'a str) -> impl Iterator<Item = &'a str> {
        self.named.iter().filter(move |n| n.0 == name).map(|n| &n.1[..])
    }

    pub fn get(&self, name: &str) -> Option<&str> {
        self.named.iter().find(|n| n.0 == name).map(|n| &n.1[..])
    }

    pub fn number<T: FromStr<Err: Debug>>(&self, name: &str) -> Option<T> {
        self.get(name).map(|n| n.parse().unwrap_or_else(|_| panic!("{name} needs a number, not {n}")))
    }

    /// All words from the i-th on.
    pub fn from(&self, i: usize) -> &[String] {
        self.words.get(i..).unwrap_or_default()
    }

    /// The i-th word, which has to be there. `what`: what it stands for.
    pub fn word(&self, i: usize, what: &str) -> &str {
        self.maybe(i).unwrap_or_else(|| panic!("{what} is missing"))
    }

    pub fn maybe(&self, i: usize) -> Option<&str> {
        self.words.get(i).map(|w| &w[..])
    }

    /// The i-th word as a number, which has to be there.
    pub fn count<T: FromStr<Err: Debug>>(&self, i: usize, what: &str) -> T {
        self.word(i, what).parse().unwrap_or_else(|_| panic!("{what} has to be a number"))
    }
}
