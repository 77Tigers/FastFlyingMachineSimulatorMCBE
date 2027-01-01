//! Builders that work together. All of them run the same program in step, each with its own random numbers; at some points everyone tells the
//! others what it has, and goes on when it has heard from all of them. So nobody needs the memory of another one: they can be threads, or
//! workers of a web page, which can only send messages.
use super::{side_by_side, Placed, Source, State, Found, Layout, Cell, Bits, Kind, Few, Arc};
use crate::construct::borders::Heading;
use crate::construct::physics::{Carry, Joint, Link, On, Piston, Role, Shot, Track, World};
use std::future::{poll_fn, Future};
use std::ops::Range;
use std::sync::mpsc::{channel, Receiver, Sender};
use std::task::{Context, Poll, Waker};

/// How one builder reaches the others. What one sends to another arrives in the same order.
pub trait Line {
    fn tell(&self, to: usize, what: &[u8]);
    /// The next thing that this one sent, or None if it is not there yet: then the program stops for a while.
    fn hear(&self, from: usize) -> Option<Vec<u8>>;
}

/// The builders 0 to `count`, seen by number `me`. `count` is a power of two.
pub struct Crew<'a> {
    pub line: &'a dyn Line,
    pub me: usize,
    pub count: usize,
}

impl Crew<'_> {
    /// Everyone in `all` gives something, and gets what each of them gave, in order.
    pub(super) async fn share<T: Pack>(&self, all: Range<usize>, mine: T) -> Vec<T> {
        let mut bytes = vec![];
        if all.len() > 1 {
            mine.pack(&mut bytes);
        }
        all.clone().filter(|&to| to != self.me).for_each(|to| self.line.tell(to, &bytes));
        let (mut mine, mut out) = (Some(mine), vec![]);
        for from in all {
            out.push(if from == self.me { mine.take().unwrap() } else {
                let heard = poll_fn(|_| self.line.hear(from).map_or(Poll::Pending, Poll::Ready)).await;
                T::unpack(&mut &heard[..])
            });
        }
        out
    }
}

/// Runs the program of every builder on a thread of its own.
pub(super) fn threads<T: Send>(count: usize, program: impl AsyncFn(Crew) -> T + Sync) -> Vec<T> {
    struct Wires(Vec<Sender<Vec<u8>>>, Vec<Receiver<Vec<u8>>>);
    impl Line for Wires {
        fn tell(&self, to: usize, what: &[u8]) {
            self.0[to].send(what.to_vec()).unwrap();
        }
        fn hear(&self, from: usize) -> Option<Vec<u8>> {
            Some(self.1[from].recv().unwrap())
        }
    }
    let mut wires: Vec<Wires> = (0..count).map(|_| Wires(vec![], vec![])).collect();
    for from in 0..count {
        for to in 0..count {
            let (send, hear) = channel();
            wires[from].0.push(send);
            wires[to].1.push(hear);
        }
    }
    let program = &program;
    side_by_side(wires.into_iter().enumerate().map(|(me, wires)| move || {
        let mut work = std::pin::pin!(program(Crew { line: &wires, me, count }));
        match work.as_mut().poll(&mut Context::from_waker(Waker::noop())) {
            Poll::Ready(out) => out,
            Poll::Pending => unreachable!("a thread waits inside `hear`"),
        }
    }).collect())
}

/// Something that can be sent as bytes.
pub(super) trait Pack: Sized {
    fn pack(&self, to: &mut Vec<u8>);
    fn unpack(from: &mut &[u8]) -> Self;
}

macro_rules! numbers {
    ($($t:ty)*) => {$(impl Pack for $t {
        fn pack(&self, to: &mut Vec<u8>) {
            to.extend(self.to_le_bytes());
        }
        fn unpack(from: &mut &[u8]) -> Self {
            let (first, rest) = from.split_at(size_of::<$t>());
            *from = rest;
            <$t>::from_le_bytes(first.try_into().unwrap())
        }
    })*};
}
numbers!(u8 u16 u32 i32 usize u64 f64);

macro_rules! tuples {
    ($($($t:ident)*;)*) => {$(impl<$($t: Pack),*> Pack for ($($t,)*) {
        #[allow(non_snake_case)]
        fn pack(&self, to: &mut Vec<u8>) {
            let ($($t,)*) = self;
            $($t.pack(to);)*
        }
        fn unpack(from: &mut &[u8]) -> Self {
            ($($t::unpack(from),)*)
        }
    })*};
}
tuples!(A B; A B C;);

macro_rules! parts {
    ($($name:ident $(<$t:ident>)? { $($part:ident)* })*) => {$(impl$(<$t: Pack>)? Pack for $name$(<$t>)? {
        fn pack(&self, to: &mut Vec<u8>) {
            $(self.$part.pack(to);)*
        }
        fn unpack(from: &mut &[u8]) -> Self {
            $name { $($part: Pack::unpack(from)),* }
        }
    })*};
}
pub(super) use parts;
parts! {
    Placed { job orbit spot at needs source blocks leans }
    Source { segment kind at through relay shared }
    State { choice ties joined glue sources pistons orbits symmetry middle along }
    Found { state weights energy best rank }
    Layout { world cells pistons counted }
    World { c heading segments slime pistons together relays }
    Link { from on to ahead }
    Joint { of with tick blocks }
    Piston { sticky face victim column roles }
    Role { track shots x carry wait shoves leaves }
    Shot { fire hold }
    Cell { segment kind lane x }
}

impl Pack for Track {
    fn pack(&self, to: &mut Vec<u8>) {
        (self.c, self.moves.clone()).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        let (c, moves) = Pack::unpack(from);
        Track::new(c, moves)
    }
}

impl Pack for Bits {
    fn pack(&self, to: &mut Vec<u8>) {
        self.iter().collect::<Vec<_>>().pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        Vec::unpack(from).into_iter().collect()
    }
}

impl Pack for Carry {
    fn pack(&self, to: &mut Vec<u8>) {
        (self.any, self.iter().collect::<Vec<_>>()).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        let (any, by): (bool, Vec<usize>) = Pack::unpack(from);
        let mut carry = Carry::default();
        carry.any = any;
        for s in by { carry.add(s); }
        carry
    }
}

impl Pack for bool {
    fn pack(&self, to: &mut Vec<u8>) {
        u8::from(*self).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        u8::unpack(from) == 1
    }
}
impl Pack for Heading {
    fn pack(&self, to: &mut Vec<u8>) {
        (*self == Heading::Up).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        if bool::unpack(from) { Heading::Up } else { Heading::Sideways }
    }
}
impl Pack for On {
    fn pack(&self, to: &mut Vec<u8>) {
        (*self == On::Pulse).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        if bool::unpack(from) { On::Pulse } else { On::Still }
    }
}
impl Pack for Kind {
    fn pack(&self, to: &mut Vec<u8>) {
        match *self {
            Kind::Glue => (0u8, 0u8),
            Kind::Redstone => (1, 0),
            Kind::Observer(d) => (2, d),
            Kind::Rod(d) => (3, d),
            Kind::Stone => (4, 0),
            Kind::Glass => (5, 0),
            Kind::Terracotta => (6, 0),
        }.pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        match <(u8, u8)>::unpack(from) {
            (0, _) => Kind::Glue,
            (1, _) => Kind::Redstone,
            (2, d) => Kind::Observer(d),
            (3, d) => Kind::Rod(d),
            (4, _) => Kind::Stone,
            (5, _) => Kind::Glass,
            _ => Kind::Terracotta,
        }
    }
}
impl<T: Pack> Pack for Option<T> {
    fn pack(&self, to: &mut Vec<u8>) {
        self.is_some().pack(to);
        if let Some(one) = self { one.pack(to); }
    }
    fn unpack(from: &mut &[u8]) -> Self {
        bool::unpack(from).then(|| T::unpack(from))
    }
}
impl<T: Pack> Pack for Vec<T> {
    fn pack(&self, to: &mut Vec<u8>) {
        self.len().pack(to);
        for one in self { one.pack(to); }
    }
    fn unpack(from: &mut &[u8]) -> Self {
        (0..usize::unpack(from)).map(|_| T::unpack(from)).collect()
    }
}
impl<T: Pack + Copy + Default> Pack for Few<T> {
    fn pack(&self, to: &mut Vec<u8>) {
        self.len().pack(to);
        self.iter().for_each(|one| one.pack(to));
    }
    fn unpack(from: &mut &[u8]) -> Self {
        let mut few = Few::default();
        (0..usize::unpack(from)).for_each(|_| few.push(T::unpack(from)));
        few
    }
}
impl<T: Pack> Pack for Arc<T> {
    fn pack(&self, to: &mut Vec<u8>) {
        (**self).pack(to);
    }
    fn unpack(from: &mut &[u8]) -> Self {
        Arc::new(T::unpack(from))
    }
}
