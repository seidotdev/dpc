use rutis::host::CtxHost;
use rutis::{Ctx, Plugin};
use std::sync::{
    Arc,
    atomic::{AtomicBool, Ordering::SeqCst},
};
use std::time::Instant;
use tokio::{process::Command, sync::watch};

#[derive(Clone)]
struct Gate {
    cancel: watch::Sender<bool>,
    busy: watch::Receiver<bool>,
}
impl Gate {
    async fn stop(mut self) {
        self.cancel.send_replace(true);
        self.busy.wait_for(|b| !*b).await.expect("worker vanished");
    }
}
impl Plugin for Gate {
    type Deps = ();
    async fn apply(&self, ctx: &Ctx, (): ()) -> rutis::Result {
        let gate = self.clone();
        ctx.effect(|| async move {
            gate.stop().await;
            Ok(())
        })?;
        Ok(())
    }
}

async fn trial(root: &Ctx, managed: bool, child: bool, i: i32) {
    let (cancel, mut rx) = watch::channel(false);
    let (tx, busy) = watch::channel(true);
    let reaped = Arc::new(AtomicBool::new(false));
    let signal = reaped.clone();
    let mut proc = child.then(|| {
        Command::new("sleep")
            .arg("60")
            .kill_on_drop(true)
            .spawn()
            .unwrap()
    });
    let worker = tokio::spawn(async move {
        rx.wait_for(|x| *x).await.unwrap();
        if let Some(ref mut p) = proc {
            p.kill().await.unwrap();
            p.wait().await.unwrap();
        }
        signal.store(true, SeqCst);
        tx.send_replace(false);
        tx
    });
    let gate = Gate { cancel, busy };
    let start = Instant::now();
    let fiber = if managed {
        let f = root.plugin(gate.clone());
        (&f).await.unwrap();
        Some(f)
    } else {
        None
    };
    let mount = start.elapsed().as_nanos();
    let start = Instant::now();
    if let Some(f) = fiber {
        f.dispose().await.unwrap()
    } else {
        gate.stop().await
    };
    let elapsed = start.elapsed().as_nanos();
    let early = !reaped.load(SeqCst);
    let tx = worker.await.unwrap();
    let residue = *tx.borrow();
    if i >= 0 {
        println!("{i},{managed},{child},{mount},{elapsed},{early},{residue}");
    }
}
#[tokio::main(worker_threads = 2)]
async fn main() {
    let ctx = Ctx::root_with(tokio::runtime::Handle::current());
    println!("pair,rutis,child,mount_ns,drain_ns,early,busy");
    for child in [false, true] {
        for i in -3..30 {
            for m in [i % 2 == 0, i % 2 != 0] {
                tokio::time::timeout(std::time::Duration::from_secs(5), trial(&ctx, m, child, i))
                    .await
                    .unwrap();
            }
        }
    }
    ctx.shutdown().await.unwrap();
}
