"""Probe late returns after a real plugin installation in a throwaway export."""
import csv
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
    with (root/'results/install.csv').open('w',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(['candidate','old','return','accepted','still_due'])
        for fixed in (False,True):
            tag = ''
            if fixed:
                from candidate import fence
                fence(base)
                tag='g, '
            body = prior + 'fn dpc_install() {\nfor old in [true,false] { for kind in ["next","failed","refused"] {' + setup + """
                assert_eq!(failed("1"), EventFact::Runs(1));
                let offered = due().remove(0);
                let now = block_on(s.pool.install_plugin(s.a, &content("2"))).unwrap();
                assert_eq!(now.id, plugin.id);
                assert_ne!(now.generation, plugin.generation);
                let g = if old { plugin.generation } else { now.generation };
                let answer = match kind {
                    "next" => Stepped::Next(g,Box::new(Next::read(&json!({"done":"ok"})).unwrap())),
                    "failed" => Stepped::Failed(TAG"failed".into()),
                    _ => Stepped::Refused(TAG"refused".into()),
                };
                let accepted = step(&offered,&answer);
                let still = due().iter().any(|r| r.id==offered.id && r.revision==offered.revision);
                println!("DPC_ROW {old},{kind},{accepted},{still}");
            }}}
            """.replace('TAG',tag)
            (store/'tests/dpc_install.rs').write_text(body)
            log=subprocess.check_output([cargo,'test','--locked','-p','sei-store','--test','dpc_install',
                'dpc_install','--','--nocapture'],cwd=work,env=env,text=True)
            rows=[line.split('DPC_ROW ')[-1].split(',') for line in log.splitlines() if 'DPC_ROW ' in line]
            assert len(rows)==6,log
            for row in rows:
                writer.writerow([int(fixed),*row])
                out.flush()
                if fixed:
                    assert (row[2]=='true') != (row[0]=='true') and row[3]==row[0],row
