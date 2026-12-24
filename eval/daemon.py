"""Run only inside a disposable guest. Instrument scheduling, never the decision."""
import os
from pathlib import Path
import subprocess
import tempfile
from candidate import fence

def output(*args):
    return subprocess.check_output(args,text=True).strip()

if (os.environ.get('DPC_DISPOSABLE_VM')!='1' or output('uname')!='Darwin'
        or output('sysctl','-n','kern.hv_vmm_present')!='1' or 'virtiofs' in output('mount')):
    raise SystemExit('Use an isolated disposable macOS guest.')

root=Path(__file__).resolve().parents[1]
pin='7314dae4fc372d83b89ed602bf4c0d2d34f362a7'
work=Path(tempfile.mkdtemp(dir=root/'.tools'))
print(work,flush=True)
with subprocess.Popen(['git','-C',os.environ.get('SEI_DIR',root.parent/'sei'),
                       'archive',pin],stdout=subprocess.PIPE) as archive:
    subprocess.run(['tar','-x','-C',work],stdin=archive.stdout,check=True)
    assert archive.wait()==0
base=work/'crates'
cli=base/'sei-cli/tests/exec/plugged.rs'
daemon=base/'sei-control/src/daemon/flows.rs'
src=daemon.read_text()
call='shared.store.step_flow(due.id, due.revision, &came).await'
assert src.count(call)==1
barrier=r'''
    let root = std::path::Path::new("BARRIER");
    let first = matches!(&came, Stepped::Failed(..)) && !root.join("ready").exists();
    if first {
        std::fs::write(root.join("ready"), b"failed").unwrap();
        for _ in 0..600 {
            if root.join("release").exists() { break }
            tokio::time::sleep(std::time::Duration::from_millis(50)).await;
        }
        assert!(root.join("release").exists());
    }
    let result = CALL;
    if first {
        std::fs::write(root.join("outcome"), result.as_ref().unwrap().to_string()).unwrap();
    }
    result'''.replace('CALL',call)
stock=cli.read_text()
setup=stock.split('fn a_ci_failure_becomes_one_piece_of_work_that_goes_on_after_everything_was_down() {')[1].split('    for delivery in')[0]
setup=setup.replace('place.join("run"), TRIAGE','place.join("run"), "#!/bin/sh\nexit 3\n"')
if not os.getenv("DPC_UNSIGNED"):
    setup=setup.replace('let author = Author::new();','let author = Author::new(); assert!(author.sei(&["plugin","key","mine"]).status.success());').replace('"pack", "triage"', '"pack", "triage", "--key", "mine"')
upgrade=setup[setup.index('    fs::write(place.join("plugin.json")'):setup.index('    let list = parsed')]
trial=r'''
#[test]
fn dpc_daemon_return() {
SETUP
    let sync=std::path::Path::new("BARRIER");
    assert_eq!(tell("first", &event("quick", "c1", 1)),202);
    wait_for("old failure", || sync.join("ready").exists());
    let mut manifest = manifest;
    manifest["version"]=json!("2");
    fs::write(place.join("run"), "#!/bin/sh\nread line\necho '{\"done\":{\"output\":{\"done\":\"ok\"}}}'\n").unwrap();
UPGRADE
    let current = parsed(home, &["plugin", "list", "--project", &project, "--json"]);
    assert_eq!(current["plugins"][0]["version"], "2");
    assert_eq!(current["plugins"][0]["id"] == plugin, SAME_ID);
    fs::write(sync.join("release"), b"ok").unwrap();
    wait_for("decision", || sync.join("outcome").exists());
    let accepted=fs::read_to_string(sync.join("outcome")).unwrap();
    println!("DPC_RESULT {accepted}");
    drop(up);
}
'''.replace('SAME_ID','false' if os.getenv('DPC_UNSIGNED') else 'true').replace('SETUP',setup).replace('UPGRADE',upgrade)
env=dict(os.environ,CARGO_INCREMENTAL='0',CARGO_PROFILE_TEST_DEBUG='0',CARGO_PROFILE_DEV_DEBUG='0',
         CARGO_TARGET_DIR=str(work/'target'),RUSTC=output('rustup','which','rustc'))
env.pop('RUSTC_WRAPPER',None)
with (root/'results'/('unsigned.csv' if os.getenv('DPC_UNSIGNED') else 'daemon.csv')).open('w') as f:
    print('candidate,active_version,old_failure_accepted',file=f,flush=True)
    for candidate in (0,1):
        path=work/str(candidate)
        path.mkdir()
        if candidate:
            fence(base)
            src=src.replace('Stepped::Failed(', 'Stepped::Failed(plugin.generation, ').replace(
                'Stepped::Refused(', 'Stepped::Refused(plugin.generation, ')
        daemon.write_text(src.replace(call,barrier.replace('BARRIER',str(path))))
        cli.write_text(stock+trial.replace('BARRIER',str(path)))
        subprocess.run([output('rustup','which','cargo'),'test','--locked','-p','sei-cli',
                        '--test','exec','dpc_daemon_return','--','--nocapture'],cwd=work,env=env,check=True)
        result=(path/'outcome').read_text()
        print(candidate,2,result,sep=',',file=f,flush=True)
        if candidate:
            assert result=='false'
