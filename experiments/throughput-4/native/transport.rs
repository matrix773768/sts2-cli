//! One outstanding public lookup for each suspended Rust future.
use std::future::{poll_fn, Future};
use std::sync::Mutex;
use std::task::{Context, Poll, Waker};
use std::io::{self, Write};

#[derive(Default)]
struct Pending {
    outgoing: Option<String>,
    incoming: Option<String>,
}

#[derive(Default)]
pub struct Exchange(Mutex<Pending>);

impl Exchange {
    pub fn question(&self) -> String {
        let mut pending = self.0.lock().unwrap();
        assert!(pending.incoming.is_none());
        pending.outgoing.take().expect("pending battle without a question")
    }

    pub fn respond(&self, response: String) {
        let mut pending = self.0.lock().unwrap();
        assert!(pending.outgoing.is_none() && pending.incoming.is_none());
        pending.incoming = Some(response);
    }
}

pub async fn ask(exchange: Option<&Exchange>, message: String) -> String {
    let Some(exchange) = exchange else {
        println!("{message}");
        io::stdout().flush().unwrap();
        let mut line = String::new();
        assert!(io::stdin().read_line(&mut line).unwrap() > 0, "legacy peer closed");
        return line;
    };
    let mut message = Some(message);
    poll_fn(|_| {
        let mut pending = exchange.0.lock().unwrap();
        if let Some(message) = message.take() {
            assert!(pending.incoming.is_none() && pending.outgoing.is_none());
            pending.outgoing = Some(message);
            Poll::Pending
        } else {
            Poll::Ready(pending.incoming.take().expect("resumed without the matching reply"))
        }
    }).await
}

pub fn block_unpooled<T>(future: impl Future<Output=T>) -> T {
    match std::pin::pin!(future).as_mut().poll(&mut Context::from_waker(Waker::noop())) {
        Poll::Ready(result) => result,
        Poll::Pending => panic!("unpooled bridge attempted to suspend"),
    }
}
