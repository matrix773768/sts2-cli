"""Pre-0.114 unsuspended return semantics. Distinct prints for the returning cards."""
from build1 import replace as patch
def engine(files,local):
    y=patch(files['api.rs'],'INJURY..=AFTER|252)','INJURY..=AFTER|252|TRICK|BOLAS)')
    files['api.rs']=y
    files['arrows.rs']+='\n'+local('arcing')
    s=patch(files['actions.rs'],'matches!(id, HOBBLE8..=RAIN8)','matches!(id, HOBBLE8..=RAIN8|TRICK)')
    s=patch(s,'matches!(id, HOBBLE8..=OMNI8)','matches!(id, HOBBLE8..=OMNI8|TRICK)')
    s=patch(s,'HATCHET => z.x[RETURNING]','HATCHET | BOLAS => z.x[RETURNING]')
    s=patch(s,'RAIN8 | OMNI8 => (),','RAIN8 | OMNI8 | TRICK => (),')
    k='    } else if o.draw > 0 || z.x[CHOICE] != 0 {\n        o.after = k'
    s=patch(s,k,'''    } else if id==TRICK && !no_shot{
        // Check availability BEFORE the command. The arrow can also
        // return if the target dies in this command.
        assert!(z.x[CHOICE]==0 && size(z.h)<10 && o.draw==0 && z.x[REDIRECT]==0);
        add(&mut z.h,k);
'''+k)
    files['actions.rs']=s
