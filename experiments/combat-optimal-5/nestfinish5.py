"""Resume any cap-interrupted nested trial under the closing reserve."""
import nestudy5 as m,inspect
env=vars(m).copy()
exec(inspect.getsource(m.go).replace("4250","3200"),env)
env['go'](0,1,720)
