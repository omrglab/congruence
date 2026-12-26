# Hero video, after setup.py and stage.py: set_frame(f) puts units, LEDs, lamps, podium tops and camera at one frame of hero_state.json. Mirrors of the scene stand where they stand; only directions come from the motion file.
ST=json.load(open("C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/hero/state.json")); FR=ST["frames"]; P0=ST["P"]
YK=[u["mesh"] for u in LAY["units"] if "yoke body (printed)" in u["objs"] or "panel LED emitters 3535" in u["objs"]]; HD_=[u["mesh"] for u in LAY["units"] if "mirror glass" in u["objs"]]; BS=[u["mesh"] for u in LAY["units"] if "light ring (PETG translucent)" in u["objs"]]; PX=[u["mesh"] for u in LAY["units"] if "LED pixels WS2812B" in u["objs"]]
Y0=[next(math.degrees(math.atan2(-u["M"][k][1][1],-u["M"][k][0][1])) for u in LAY["units"] if u["mesh"] in YK) for k in range(16)]; SC=[LAY["led"][k] for k in range(16)]

RMX={}                                                           # W/sr per unit of LED colour
for j_,(c,q) in enumerate(LT): i=max(range(3),key=lambda i:SC[q["unit"]][i]); RMX[j_]=q["I"][i]/SC[q["unit"]][i]
HIT=[]
def lamp(name,at,to,w_,h_,rad=4000.):
    a=next((x for x in AS.get_all_level_actors() if x.get_actor_label()==name and x.get_component_by_class(unreal.RectLightComponent)),None) or AS.spawn_actor_from_class(unreal.RectLight,V(0,0,0)); a.set_actor_label(name); a.set_actor_location_and_rotation(V(*at),unreal.MathLibrary.make_rot_from_x(V(*to)),False,False); c=a.get_component_by_class(unreal.RectLightComponent)
    for k_,v_ in (("mobility",unreal.ComponentMobility.MOVABLE),("intensity_units",unreal.LightUnits.CANDELAS),("source_width",w_),("source_height",h_),("barn_door_angle",88.0),("barn_door_length",0.0),("attenuation_radius",rad)): c.set_editor_property(k_,v_)
    return c
def glowc(c,col,I):                                              # W/sr per colour value 1
    m_=max(max(col),1e-6); c.set_light_color(LC(*[max(x,0)/m_ for x in col],1),True); c.set_intensity(K*I*m_)
HIT=[lamp("land %02d"%k,(0,0,800),(0,0,-1),14.,14.) for k in range(16)]
for a in AS.get_all_level_actors():
    if a.get_actor_label().startswith("hit "): a.get_component_by_class(unreal.RectLightComponent).set_intensity(0)
WASH=lamp("wash",(0,2090,230),(0,-1,0),900.,400.,6000.); glowc(WASH,(1.18,1.,.74),.36/(9*4*math.pi)*36)                     # the stills' one dim light behind the camera
TOP=[lamp("podium light %d"%i,p,(0,0,1),57.6,57.6,900.) for i,p in enumerate(((-45.25,713,90.8),(45.25,713,74.8)))]; TI=.133*2/3    # tops at two thirds
def sc_mats(key): return [k for k,m in LAY["mats"].items() if key in m["name"]]
for k,m in LAY["mats"].items():                                  # monitors and the sensor's red dots
    if m.get("radiance") and "lightbox" not in m["name"]: ml.set_material_instance_vector_parameter_value(MI[k],"Emit",LC(*[K*x for x in m["radiance"]],1)); ml.update_material_instance(MI[k])
BOX=[k for k in sc_mats("lightbox")]
def rot(n,pan):                                                  # mirror head: X = across, Y = -normal
    h=math.radians(pan); x=(-math.sin(h),math.cos(h),0.); y=[-a for a in n]; z=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]); return x,y,z
def mat4(x,y,z,p): return [[x[i],y[i],z[i],p[i]] for i in range(3)]
def yoke(pan): h=math.radians(pan); return (-math.sin(h),math.cos(h),0.),(-math.cos(h),-math.sin(h),0.),(0.,0.,1.)
def pose_units(F):
    for k in range(16):
        x,y,z=yoke(F["pan"][k]); p,r=xf(mat4(x,y,z,P0[k]))
        for m in YK: UN[(m,k)].set_actor_location_and_rotation(p,r,False,False)
        x,y,z=rot(F["n"][k],F["pan"][k]); p,r=xf(mat4(x,y,z,P0[k])); [UN[(m,k)].set_actor_location_and_rotation(p,r,False,False) for m in HD_]
def shine(F,cap=1.0):
    A_=[[min(cap,x) for x in c] for c in F["arms"]]; B_=[[min(cap,x) for x in c] for c in F["base"]]
    for k in range(16):
        for d,v,b_ in ((D1,A_[k],brightness.PANEL),(D2,B_[k],brightness.DIE)): ml.set_material_instance_vector_parameter_value(OV[k][d],"Emit",LC(*[K*b_*x for x in v],1)); ml.update_material_instance(OV[k][d])
        for m in YK+HD_: UN[(m,k)].static_mesh_component.set_default_custom_primitive_data_vector3(0,V(*[K*brightness.PANEL*x for x in A_[k]]))
        for m in BS: UN[(m,k)].static_mesh_component.set_default_custom_primitive_data_vector3(0,V(*[K*brightness.DIE*x for x in B_[k]]))
    for j_,(c,q) in enumerate(LT):
        k=q["unit"]; col=(A_ if q["kind"] else B_)[k]; glowc(c,col,RMX[j_]*LV[q["kind"]])
        if q["kind"]:
            a=math.radians(F["pan"][k]-Y0[k]); s_,c_=math.sin(a),math.cos(a); d=[q["c"][i]+q["n"][i]*.004-P0[k][i] for i in range(2)]; n_=(q["n"][0]*c_-q["n"][1]*s_,q["n"][0]*s_+q["n"][1]*c_); pz=(P0[k][0]+d[0]*c_-d[1]*s_,P0[k][1]+d[0]*s_+d[1]*c_)
            c.get_owner().set_actor_location_and_rotation(V(pz[0]*100,-pz[1]*100,q["c"][2]*100),unreal.MathLibrary.make_rot_from_xz(V(n_[0],-n_[1],0),V(0,0,1)),False,False)
    for k in range(16): e,m=F["end"][k],(F["norm"][k] if F["end"][k][2]<5.5 or abs(F["norm"][k][2])>.5 else (0.,0.,-1.)); HIT[k].get_owner().set_actor_location_and_rotation(V((e[0]+.35*m[0])*100,-(e[1]+.35*m[1])*100,(e[2]+.35*m[2])*100),unreal.MathLibrary.make_rot_from_x(V(m[0],-m[1],m[2])),False,False); glowc(HIT[k],F["beam"][k],.1005*.8*.9*.55/math.pi)
    m_=max(max(F["pod"]),1e-6); lv=min(1,max(F["pod"])*1.0); hue=[x/m_ for x in F["pod"]]; col=[TI*(x*.98+.02*max(F["pod"])) for x in F["pod"]]
    for b in BOX: ml.set_material_instance_vector_parameter_value(MI[b],"Emit",LC(*[K*x for x in col],1)); ml.update_material_instance(MI[b])
    for c in TOP: glowc(c,col,.576**2)
def look_roll(C,dof=True):
    o,t=V(C["o"][0]*100,-C["o"][1]*100,C["o"][2]*100),V(C["t"][0]*100,-C["t"][1]*100,C["t"][2]*100); r=unreal.MathLibrary.find_look_at_rotation(o,t); r.roll=C_ROLL*(C.get("roll") or 0); cam.set_actor_location_and_rotation(o,r,False,False); cc.field_of_view=2*math.degrees(math.atan(18/C["f"])); N=C.get("n") or C.get("N"); f_=C.get("focus")
    post(depth_of_field_sensor_width=36.0,depth_of_field_fstop=float(N or 32),depth_of_field_focal_distance=f_*100.0 if (N and dof) else 0.0)
C_ROLL=-1.0
def set_frame(f,cam_=None): F=FR[f]; pose_units(F); shine(F,CAP.get(F["shot"],1.0)); look_roll(cam_ or F["cam"])
CAP={7:.35}                                                      # white LED flashes dimmed in the burst (shot list)
print("HERO STAGE READY",len(FR),YK,HD_,BS,"pods",BOX)
