"""Drive the unmodified store through its public API. No direct SQL fixtures."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
pin = '7314dae4fc372d83b89ed602bf4c0d2d34f362a7'
env = dict(os.environ, CARGO_PROFILE_TEST_DEBUG='0', CARGO_INCREMENTAL='0')
cargo = subprocess.check_output(['rustup', 'which', 'cargo'], text=True).strip()

with tempfile.TemporaryDirectory(dir=root/'.tools') as folder:
    work = Path(folder)
    with subprocess.Popen(['git','-C',os.environ.get('SEI_DIR',root.parent/'sei'),
                           'archive',pin],stdout=subprocess.PIPE) as archive:
        subprocess.run(['tar','-x','-C',work],stdin=archive.stdout,check=True)
        assert archive.wait()==0
    env['CARGO_TARGET_DIR'] = str(work/'target')
    base = work/'crates'
    store = base/'sei-store'
    fixture = (store/'tests/bots.rs').read_text()
    # Reuse the public API setup through the first real due step.
    prior, rest = fixture.split('fn a_piece_of_work_of_a_plugin_goes_one_step_on_for_each_reason_and_never_twice() {')
    setup = rest.split('    // The same commit')[0]
    body=prior+'fn dpc_population() {\n'+setup+"""
        for _ in 1..200 { add(&rule(own, false)).unwrap(); }
        let sleep = next(json!({"wait":{"on":["check_run"],"match":{"sha":"wake"},"hours":1},"state":"pending"}));
        for i in 0..50 {
            let k = i.to_string();
            let n = tell(&k,"check_run.completed",&k,"failure");
            assert_eq!(n,EventFact::Runs(200));
            let batch=block_on(s.pool.due_flows(201)).unwrap();
            assert_eq!(batch.len(),200);
            for offer in batch { assert!(step(&offer,&sleep)); }
        }
        assert!(due().is_empty());
        let all=block_on(s.pool.flows(s.a,10001)).unwrap();
        let mut counts=std::collections::HashMap::new();
        let mut ids=std::collections::HashSet::new();
        for r in all {
            assert_eq!(r.phase,"waiting");
            assert!(ids.insert(r.id));
            *counts.entry(r.rule).or_insert(0)+=1;
        }
        assert_eq!(ids.len(),10000);
        assert_eq!(counts.len(),200);
        assert!(counts.values().all(|v| *v==50));
        println!("DPC_WAIT {} {}",counts.len(),ids.len());
        assert_eq!(tell("signal","check_run.completed","wake","success"),EventFact::Runs(10000));
        let ready=block_on(s.pool.flows(s.a,10001)).unwrap().iter().filter(|r| r.phase=="ready").count();
        let first=block_on(s.pool.due_flows(8)).unwrap().len();
        println!("DPC_WAKE {ready} {first}");
        assert_eq!((ready,first),(10000,8));
    }
    """
    (store/'tests/dpc_population.rs').write_text(body)
    subprocess.run([cargo,'test','--locked','-p','sei-store','--test','dpc_population',
                'dpc_population','--','--nocapture'],cwd=work,env=env,check=True)
