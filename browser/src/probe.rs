//! This module exists only in the test binary. For the redirect test the
//! sandbox runs it as /witness, ahead of Chrome, in the private namespace.
use std::{
    cell::Cell,
    io::{self, Read, Write},
    net::{TcpListener, TcpStream},
    process::Command,
    time::Duration,
};

thread_local! {
    pub(crate) static ENABLED: Cell<bool> = const { Cell::new(false) };
}

pub(crate) fn inside() {
    let parent = std::env::var("TEST_PARENT_NET").unwrap();
    assert!(parent.starts_with("net:["));
    assert_ne!(
        std::fs::read_link("/proc/self/ns/net").unwrap(),
        std::path::Path::new(&parent)
    );
    let binary = std::env::var("TEST_BROWSER").unwrap();
    assert!(matches!(
        binary.as_str(),
        "/opt/google/chrome/chrome" | "/usr/lib/chromium/chromium"
    ));
    // First prove the receiver is live on the exact address. Consume that
    // one control byte before Chrome is launched.
    let listener = TcpListener::bind("127.0.0.1:18082").unwrap();
    let mut control = TcpStream::connect(listener.local_addr().unwrap()).unwrap();
    control.write_all(b"x").unwrap();
    let mut byte = [0; 1];
    listener.accept().unwrap().0.read_exact(&mut byte).unwrap();
    assert_eq!(&byte, b"x");
    drop(control);
    listener.set_nonblocking(true).unwrap();
    let result = Command::new(binary)
        .args(crate::launch::FLAGS)
        .env_remove("TEST_BROWSER")
        .env_remove("TEST_PARENT_NET")
        .status()
        .unwrap();
    assert!(result.success());
    // Chrome is gone, so a pending socket with HTTP bytes is definitive
    // evidence of a request. No request contents are logged.
    loop {
        match listener.accept() {
            Ok((mut socket, _)) => {
                socket
                    .set_read_timeout(Some(Duration::from_millis(100)))
                    .unwrap();
                assert_eq!(socket.read(&mut byte).unwrap(), 0);
            }
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => break,
            Err(e) => panic!("receiver unavailable: {e}"),
        }
    }
}
