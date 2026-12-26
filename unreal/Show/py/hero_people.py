# The two visitors of slide 2 (pose2.py, clothes from PeopleTest/import/tailored) standing at the podiums, lit by this room. After hero_stage.py. PeopleTest's room frame is this one turned by 180 degrees.
PT="C:/Congruence/viz/unreal/PeopleTest/"
def src(f,a=None,b=None): s=open(PT+"py/"+f,encoding="utf-8").read(); s=s[s.index(a):] if a else s; return s[:s.index(b)] if b else s
exec(src("hand_stage.py","def pbr","def stage("),globals())
_mat=MA; _look=look; R0_=R_                                        # reach.py and pose.py use other meanings for a few names
exec(src("pose.py","M = unreal"),globals()); exec(src("reach.py","def sub"),globals()); exec(src("slide2/people.py","E_="),globals()); exec(src("slide2/dress_fix.py","def keep_up"),globals()); exec(src("slide2/stage.py","def dress",'\nfor c in ("ShowFlag'),globals()); exec(src("slide2/wear.py","WORN={}"),globals())
PALM1,PALM2=(45.3,-714,113),(-45.3,-714,100); PA=person("visitorC","S_Casual",{},(.62,.45)); PB=person("visitorD","S_Updo",{},None); [dress(a,(.018,.020,.026),(.012,.012,.013)) for a in (PA,PB)]; keep_up(PA); keep_up(PB)
pose_person(PA,"hvA",palm=PALM1,yaw=3,at=(58,-765),body_yaw=-16,size=1.141,lean=0,head=(-6,-16),rest=True); pose_person(PB,"hvB",palm=PALM2,yaw=2,at=(-44,-764),body_yaw=-13,size=1.046,lean=0,head=(-9,-14),rest=True)
wear(PT+"import/tailored/A",PA,(.30,.30,.29),(.05,.053,.062)); wear(PT+"import/tailored/B",PB,(.27,.23,.19),(.045,.045,.052))
for a in [PA,PB]+[x for v in WORN.values() for x in v]:                                                                                  # turn everything half round the ring's axis
    p,r=a.get_actor_location(),a.get_actor_rotation(); a.set_actor_location_and_rotation(V(-p.x,-p.y,p.z),unreal.Rotator(roll=r.roll,pitch=r.pitch,yaw=r.yaw+180),False,False)
def people(on):
    for a in [PA,PB]+[x for v in WORN.values() for x in v]: a.set_actor_hidden_in_game(not on); a.set_is_temporarily_hidden_in_editor(not on)
print("PEOPLE",PA.get_actor_location(),PB.get_actor_location(),{k:len(v) for k,v in WORN.items()})
