def fence(base):
    store = base/"sei-store"
    # Narrow research variant of the store API. All result cases carry the epoch.
    types = base/'sei-types/src/store.rs'
    prefix,enum = types.read_text().split('pub enum Stepped {')
    types.write_text(prefix+'pub enum Stepped {'+enum.replace('Failed(String)','Failed(i64, String)',1).replace('Refused(String)','Refused(i64, String)',1))
    path = store/'src/sqlite/flows.rs'
    src = path.read_text().replace('Stepped::Next(generation, _) => Some(*generation),\n        _ => None,',
         'Stepped::Next(g, _) | Stepped::Failed(g, _) | Stepped::Refused(g, _) => *g,')
    assert 'Stepped::Failed(g, _)' in src
    path.write_text(src.replace('(?3 IS NULL OR p.generation=?3)','p.generation=?3')
        .replace('Stepped::Failed(why)','Stepped::Failed(_, why)').replace('Stepped::Refused(why)','Stepped::Refused(_, why)'))
