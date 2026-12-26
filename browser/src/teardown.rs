//! Observe only the descendants of this test's own bubblewrap process.
use super::*;
use std::time::Instant;
use std::{
    fs,
    io::{BufRead, BufReader, Read, Write},
    os::unix::fs::MetadataExt,
    process::{Command, Stdio},
};

fn descendants(pid: u32, result: &mut Vec<u32>) {
    if result.contains(&pid) {
        return;
    }
    result.push(pid);
    if let Ok(tasks) = fs::read_dir(format!("/proc/{pid}/task")) {
        for task in tasks.flatten() {
            let children = fs::read_to_string(task.path().join("children")).unwrap_or_default();
            for child in children.split_whitespace() {
                descendants(child.parse().unwrap(), result);
            }
        }
    }
}

struct Witness {
    pids: Vec<u32>,
    profile: std::path::PathBuf,
}

impl Witness {
    fn observe(pid: u32) -> Self {
        let mut pids = Vec::new();
        descendants(pid, &mut pids);
        let private = pids
            .iter()
            .skip(1)
            .find(|p| Path::new(&format!("/proc/{p}/root/tmp/profile")).is_dir())
            .expect("private profile visible in child mount");
        let root = std::path::PathBuf::from(format!("/proc/{private}"));
        for ns in ["net", "mnt", "pid"] {
            assert_ne!(
                fs::read_link(root.join(format!("ns/{ns}"))).unwrap(),
                fs::read_link(format!("/proc/self/ns/{ns}")).unwrap()
            );
        }
        let profile = root.join("root/tmp/profile");
        assert_ne!(
            fs::metadata(&profile).unwrap().dev(),
            fs::metadata("/tmp").unwrap().dev()
        );
        let mut seen_browser = false;
        for child in pids.iter().skip(1) {
            let path = std::path::PathBuf::from(format!("/proc/{child}"));
            let Ok(netns) = fs::read_link(path.join("ns/net")) else {
                continue;
            };
            assert_ne!(netns, fs::read_link("/proc/self/ns/net").unwrap());
            if fs::read_to_string(path.join("comm"))
                .is_ok_and(|name| matches!(name.trim(), "chrome" | "chromium"))
            {
                seen_browser = true;
            }
            for file in ["net/tcp", "net/tcp6"] {
                match fs::read_to_string(path.join(file)) {
                    Ok(table) => assert!(
                        !table
                            .lines()
                            .skip(1)
                            .any(|row| row.split_whitespace().nth(3) == Some("0A"))
                    ),
                    Err(e)
                        if e.kind() == io::ErrorKind::NotFound
                            && (!path.exists() || file == "net/tcp6") => {}
                    Err(e) => panic!("cannot inspect isolated socket table: {e}"),
                }
            }
        }
        assert!(seen_browser);
        Self { pids, profile }
    }

    fn gone(self) {
        let until = Instant::now() + Duration::from_secs(5);
        while self
            .pids
            .iter()
            .any(|pid| Path::new(&format!("/proc/{pid}")).exists())
        {
            assert!(Instant::now() < until, "owned descendant remained");
            std::thread::sleep(Duration::from_millis(20));
        }
        assert!(!self.profile.try_exists().unwrap());
    }
}

pub(super) fn disconnect(process: &mut Process) {
    // Reaping the bubblewrap supervisor can precede the exit of Chromium.
    // Establish loss of the browser before testing a new operation.
    let witness = Witness::observe(process.pid());
    process.abort();
    witness.gone();
}

#[test]
#[ignore = "requires isolated Linux with Chrome and bubblewrap"]
fn teardown() {
    let path = std::env::var_os("TALOS_TEST_CHROMIUM").unwrap();
    for n in 0..3 {
        let b = Browser::launch(Path::new(&path)).unwrap();
        let witness = Witness::observe(b.process.pid());
        eprintln!(
            "run {n} on {}, {} owned processes",
            b.version,
            witness.pids.len()
        );
        if n == 2 {
            drop(b);
        } else {
            b.close().unwrap();
        }
        witness.gone();
    }
}

#[test]
#[ignore = "requires isolated Linux with Chrome and bubblewrap"]
fn parent_death() {
    const WORKER: &str = "TALOS_BROWSER_KILL_TEST";
    if std::env::var_os(WORKER).is_some() {
        let path = std::env::var_os("TALOS_TEST_CHROMIUM").unwrap();
        let b = Browser::launch(Path::new(&path)).unwrap();
        println!("\nREADY {}", b.process.pid());
        io::stdout().flush().unwrap();
        let _ = io::stdin().read(&mut [0u8]);
        drop(b);
        return;
    }
    let mut child = Command::new(std::env::current_exe().unwrap())
        .args([
            "--exact",
            "teardown::parent_death",
            "--ignored",
            "--nocapture",
        ])
        .env(WORKER, "1")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let pid = BufReader::new(child.stdout.take().unwrap())
        .lines()
        .map_while(std::result::Result::ok)
        .find_map(|line| line.strip_prefix("READY ")?.parse().ok())
        .expect("worker ready");
    let witness = Witness::observe(pid);
    child.kill().unwrap();
    child.wait().unwrap();
    witness.gone();
}
