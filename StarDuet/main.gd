extends Node2D

const ROOM = preload("res://room.png")
const INK = Color("19162e")
const WHITE = Color("fff6f0")
const TEAM = [Color("65e2ff"), Color("ff92c3")]
const COLORS = [Color("ff97d9"),Color("56dfff"),Color("96ffd2"),Color("ff786e")]
const NAMES = ["Aqua","Rose"]
const POSES = ["idle","left","down","up","right","beat","shift","dip","rise","turn","sway","low","lift","tilt","pulse"]
const FRONT = preload("res://audience.png")
const NOD = preload("res://nod.png")
var motion = JSON.parse_string(FileAccess.get_file_as_string("res://motion.json"))
var camera = JSON.parse_string(FileAccess.get_file_as_string("res://camera.json"))
const KEYS = [KEY_D,KEY_F,KEY_J,KEY_K,KEY_LEFT,KEY_DOWN,KEY_UP,KEY_RIGHT]
enum {MENU, PLAY, PAUSE, RESULT, REVIEW, OUTRO}
var frames = JSON.parse_string(FileAccess.get_file_as_string("res://frames.json"))
var rest = 0.0
var cursor = 0
var running = false
var review_tail := false

func seek_frame(index):
 cursor = clampi(index,0,frames.size()-1)
 song_time = cursor/60.0
 queue_redraw()

var mode = MENU
var player = 0
var easy = true
var audio = AudioStreamPlayer.new()
var art = [[],[]]
var notes = []
var song_time = 0.0
var latency = 0.0
var balance = 0.0
var display_balance = 0.0
var weight = [1.0,1.0]
var score = 0
var combo = 0
var best = 0
var counts = [0,0,0,0]
var flash = [-2.0,-2.0,-2.0,-2.0]
var last = [-2.0,-2.0]
var lane = [0,0]
var verdict = ""
var stamp = -2.0
var length_sec = 0.0
var total = 0
var offset = 0.0
var keys_down = {}

var lights: PackedByteArray
var offsets = PackedInt32Array()

func stage_lights(f,center,scale_factor):
 var pos = offsets[f]
 var count = lights.decode_u16(pos)
 pos+=2
 var origin = center-Vector2(480,270)*scale_factor
 var unit = scale_factor/4
 for n in count:
  var code = lights[pos]
  var c = Color8(lights[pos+1],lights[pos+2],lights[pos+3],lights[pos+4])
  var a = Vector2(lights.decode_s16(pos+5),lights.decode_s16(pos+7))*unit+origin
  var b = Vector2(lights.decode_s16(pos+9),lights.decode_s16(pos+11))*unit
  match code:
   0: draw_rect(Rect2(a,b+origin-a),c)
   1: draw_circle(a,b.x,c)
   2: draw_line(a,b+origin,c,maxf(1.0,lights.decode_s16(pos+13)*unit),true)
   3:
    var e = Vector2(lights.decode_s16(pos+13),lights.decode_s16(pos+15))*unit+origin
    var h = Vector2(lights.decode_s16(pos+17),lights.decode_s16(pos+19))*unit+origin
    draw_colored_polygon(PackedVector2Array([a,b+origin,e,h]),c)
   4:
    draw_set_transform(a,0,Vector2(1,b.y/b.x))
    draw_circle(Vector2.ZERO,b.x,c)
    draw_set_transform(Vector2.ZERO)
   5: draw_arc(a,b.x,0,TAU,40,c,b.y,true)
  pos+=21

const Reel = preload("res://reel.gd")
const FLIGHT_IN = 4335
const FLIGHT_OUT = 6415
var club = Reel.new("res://club.dat")
const SCENERY_CUES = {KEY_F2:4200, KEY_F3:0, KEY_F4:6540}

# The plate only covers the space between the two bookshelves.
# Use the same camera as the original room. The foreground, actors and
# judgement are independent of the twos used by the illustrated scenery.
func club_index(f: int) -> int:
 if f>=0 and f<4495:
  return f >> 1
 if f>=6254 and f<8528:
  return 2248+((f-6254) >> 1)
 return -1

func club_draw(f: int, pan: float):
 # Cloud handles already include this exact view. Only fetch the window
 # underneath the flight layer when it isn't completely opaque.
 if f>=FLIGHT_IN+12 and f<FLIGHT_OUT-12:
  return
 var id = club_index(f)
 if id>=0:
  var layer = club.fetch(id)
  if layer:
   draw_texture(layer,Vector2(roundf(128+pan*1.18),56))

var flight = Reel.new("res://flight.dat")
var encore = Reel.new("res://encore.dat")
var chime = AudioStreamPlayer.new()
var result_time := 0.0
var milestone := 0
var marked_at := -5.0

func results():
 var j = int(result_time*60)
 var tex = encore.fetch(clampi(j-18,0,187))
 if tex:
  if j>=38:
   draw_texture(tex,Vector2.ZERO)
  elif j>=2:
   var u = smoothstep(1.0,38.0,j)
   var focus = Vector2(622+camera[-1][0]*1.18,296).lerp(Vector2(640,360),u)
   var radius = 760.0*u
   var edge = PackedVector2Array()
   var uv = PackedVector2Array()
   for k in 96:
    var pt = focus+Vector2.from_angle(TAU*k/96.0)*radius
    edge.append(pt)
    uv.append(pt/Vector2(1280,720))
   draw_polygon(edge,PackedColorArray([Color(1,1,1,smoothstep(1.0,16.0,j))]),uv,tex)
   var mag = smoothstep(1.0,9.0,j)*(1.0-smoothstep(28.0,38.0,j))
   for k in 3:
    var color = [TEAM[0],Color("ffeebe"),TEAM[1]][k]
    draw_arc(focus,radius+4*k,0,TAU,120,Color(color,mag),3.0,true)
   for k in 24:
    var p = focus+Vector2.from_angle(k*2.4+0.25*u)*(radius+(8+(k*37)%107)*mag)
    var r = (5+(k*23)%10)*mag
    var tint = [TEAM[0],Color("ffeebe"),WHITE,TEAM[1]][k%4]
    draw_line(p-Vector2(0,r),p+Vector2(0,r),tint,2,true)
    draw_line(p-Vector2(0.72*r,0),p+Vector2(0.72*r,0),tint,2,true)
 var slide = smoothstep(0.58,0.94,result_time)
 var y = roundi(720-168*slide)
 var accent = TEAM[player]
 draw_rect(Rect2(0,y,1280,169),INK)
 draw_rect(Rect2(0,y,640,4),TEAM[0])
 draw_rect(Rect2(640,y,640,4),TEAM[1])
 var rise = smoothstep(0.81,1.65,result_time)
 label(236,y+50,"STAGE  COMPLETE",27,accent)
 label(640,y+52,"%07d    /    %.1f%%" % [roundi(score*rise),100.0*score*rise/maxi(1,total*1000)],33)
 label(1044,y+50,"BEST COMBO    %d" % best,25,accent)
 label(640,y+96,"Perfect  %d         Great  %d         Good  %d         Miss  %d" % counts,23)
 label(640,y+142,"ENTER    Retry               ESC    Menu",19,accent)

func _ready():
 add_child(chime)
 chime.stream = load("res://bell.wav")
 lights = FileAccess.get_file_as_bytes("res://lighting.dat").decompress(47570044,FileAccess.COMPRESSION_DEFLATE)
 var pos = 0
 for i in frames.size():
  offsets.append(pos)
  pos+=2+lights.decode_u16(pos)*21
 assert(pos==lights.size())
 for side in 2:
  for pose in POSES:
   art[side].append(load("res://%s/%s.png" % [NAMES[side],pose]))
 add_child(audio)
 audio.stream = load("res://song.ogg")
 length_sec = audio.stream.get_length()
 latency = AudioServer.get_output_latency()
 audio.finished.connect(finish)
 queue_redraw()

func start():
 chime.stop()
 result_time = 0.0
 marked_at = -5.0
 milestone = 0
 audio.stop()
 notes.clear()
 keys_down.clear()
 total = 0
 var previous = [-1.0,-1.0]
 for row in JSON.parse_string(FileAccess.get_file_as_string("res://notes.json")):
  var side = int(row[1])
  if easy and side==player and row[0]-previous[side] < 0.265:
   continue
  previous[side] = row[0]
  if side == player:
   total += 1
  notes.append([row[0],side,int(row[2]),false,row[3],-1])
 balance = 0.0
 display_balance = 0.0
 var totals = [0.0,0.0]
 for n in notes:
  totals[n[1]] += 1.0+minf(1.0,n[4]*2)
 for side in 2:
  weight[side] = (totals[0]+totals[1])*0.5/maxf(1.0,totals[side])
 song_time = 0.0
 counts = [0,0,0,0]
 score = 0
 combo = 0
 best = 0
 stamp = -2.0
 flash.fill(-2.0)
 last.fill(-2.0)
 mode = PLAY
 audio.stream_paused = false
 audio.play()

func finish():
 if mode==REVIEW:
  review_tail = true
  seek_frame(maxi(cursor,floori(length_sec*60.0)))
  return
 song_time = maxf(song_time,length_sec)
 sustain()
 for note in notes:
  if not note[3] and note[1]==player:
   resolve(note,3)
 display_balance = balance
 rest = 0.0
 mode = OUTRO
 queue_redraw()

func resolve(note,grade):
 note[3] = true
 var side = note[1]
 var col = note[2]
 var amount = weight[side]*(1.0+minf(1.0,note[4]*2))
 var push = [1.0,0.75,0.35,-1.25][grade] if side==player else 0.86
 balance = clampf(balance*pow(0.944,amount)+(1 if side==0 else -1)*push*amount*0.0175,-0.43,0.43)
 if grade < 3:
  last[side] = song_time
  lane[side] = col
 if side != player:
  return
 stamp = song_time
 counts[grade] += 1
 verdict = ["PERFECT","GREAT","GOOD","MISS"][grade]
 combo = combo+1 if grade<3 else 0
 best = maxi(best,combo)
 if combo>0 and combo%100==0:
  marked_at = song_time
  milestone = combo
 score += [1000,700,400,0][grade]

func hit(col):
 flash[col] = song_time
 var nearest = null
 var delta = 0.151
 for note in notes:
  if note[0]>song_time+0.15:
   break
  if not note[3] and note[1]==player and note[5]<0 and note[2]==col and abs(note[0]-song_time)<delta:
   delta = abs(note[0]-song_time)
   nearest = note
 if nearest != null:
  var grade = 0 if delta<=0.05 else (1 if delta<=0.10 else 2)
  if nearest[4]>0:
   nearest[5] = grade
   last[player] = song_time
   lane[player] = col
   verdict = "HOLD"
   stamp = song_time
  else:
   resolve(nearest,grade)
 else:
  combo = 0
  verdict = "OFF BEAT"
  stamp = song_time
  balance = clampf(balance+(-0.02 if player==0 else 0.02),-0.43,0.43)
  score = maxi(0,score-80)

func sustain(released=-1):
 for n in notes:
  if n[3] or n[5]<0:
   continue
  var remaining = n[0]+n[4]-song_time
  if remaining<=0.00001 or released==n[2]:
   resolve(n,n[5] if remaining<=0.045 else 3)
  else:
   flash[n[2]] = song_time
   last[player] = song_time
   lane[player] = n[2]

func _input(e):
 if e is InputEventKey and not e.pressed and e.keycode in KEYS and mode in [PLAY,PAUSE]:
  var col = KEYS.find(e.keycode)%4
  keys_down.erase(e.keycode)
  if mode==PLAY and not keys_down.values().has(col):
   sustain(col)
  return
 if not (e is InputEventKey and e.pressed and not e.echo):
  return
 var k = e.keycode
 if mode in [MENU,REVIEW] and SCENERY_CUES.has(k):
  mode = REVIEW
  audio.stream_paused = false
  review_tail = false
  running = true
  seek_frame(SCENERY_CUES[k])
  audio.play(song_time)
  queue_redraw()
  return
 if mode==REVIEW:
  if k in [KEY_ESCAPE,KEY_F1]:
   mode = MENU
   audio.stop()
   running = false
  elif k==KEY_SPACE:
   running = not running
   if running:
    if cursor>=frames.size()-1:
     seek_frame(0)
    review_tail = song_time>=length_sec
    if not review_tail:
     audio.play(song_time)
   else:
    audio.stop()
  elif k in [KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_HOME,KEY_END]:
   audio.stop()
   running = false
   var step = {KEY_LEFT:-1,KEY_RIGHT:1,KEY_UP:60,KEY_DOWN:-60,KEY_HOME:-frames.size(),KEY_END:frames.size()}
   seek_frame(cursor+step[k])
 elif mode==MENU:
  if k==KEY_F1:
   mode = REVIEW
   audio.stream_paused = false
   review_tail = false
   running = false
   seek_frame(0)
  elif k in [KEY_LEFT,KEY_RIGHT,KEY_TAB]:
   player = 1-player
  elif k in [KEY_UP,KEY_DOWN]:
   easy = not easy
  elif k in [KEY_MINUS,KEY_EQUAL]:
   offset = clampf(offset+(0.01 if k==KEY_EQUAL else -0.01),-0.2,0.2)
  elif k in [KEY_ENTER,KEY_SPACE]:
   start()
 elif k==KEY_ESCAPE:
  chime.stop()
  audio.stop()
  mode = MENU
 elif k==KEY_R or (mode==RESULT and k==KEY_ENTER):
  start()
 elif k in [KEY_P,KEY_SPACE] and mode in [PLAY,PAUSE]:
  mode = PAUSE if mode==PLAY else PLAY
  audio.stream_paused = mode==PAUSE
  if mode==PLAY:
   for col in 4:
    if not keys_down.values().has(col):
     sustain(col)
 elif mode in [PLAY,PAUSE] and k in KEYS:
  var col = KEYS.find(k)%4
  var held = keys_down.values().has(col)
  keys_down[k] = col
  if mode==PLAY and not held:
   hit(col)
 queue_redraw()

func _process(_dt):
 if mode==RESULT:
  if result_time<3.6:
   result_time+=_dt
   queue_redraw()
  return
 if mode==OUTRO:
  rest+=_dt
  song_time=length_sec+rest
  if rest>=2.0:
   mode=RESULT
   result_time=0.0
   chime.play()
  queue_redraw()
  return
 if mode==REVIEW and running:
  if review_tail:
   song_time = minf(song_time+_dt,(frames.size()-1)/60.0)
   cursor = roundi(song_time*60.0)
   running = cursor<frames.size()-1
   queue_redraw()
   return
  seek_frame(maxi(cursor,floori((audio.get_playback_position()+AudioServer.get_time_since_last_mix()-latency)*60)))
  return
 if mode!=PLAY:
  return
 display_balance = lerpf(display_balance,balance,1.0-exp(-12.0*_dt))
 song_time = maxf(song_time,audio.get_playback_position()+AudioServer.get_time_since_last_mix()-latency-offset)
 sustain()
 for note in notes:
  if note[0]>song_time:
   break
  if not note[3]:
   if note[1]!=player:
    resolve(note,0)
   elif note[5]<0 and song_time-note[0]>0.15:
    resolve(note,3)
 queue_redraw()

func label(x,y,txt,size,col=WHITE):
 var pos = Vector2(x-600,y)
 draw_string_outline(ThemeDB.fallback_font,pos,txt,HORIZONTAL_ALIGNMENT_CENTER,1200,size,6,INK)
 draw_string(ThemeDB.fallback_font,pos,txt,HORIZONTAL_ALIGNMENT_CENTER,1200,size,col)

func arrow(x,y,i,col):
 var pts = PackedVector2Array()
 var center = Vector2(x,y)
 for p in [Vector2(-32,0),Vector2(-4,-29),Vector2(8,-17),Vector2(0,-9),Vector2(28,-9),Vector2(28,9),Vector2(0,9),Vector2(8,17),Vector2(-4,29)]:
  pts.append(center+p.rotated([0.0,-PI/2,PI/2,PI][i]))
 draw_colored_polygon(pts,col)
 pts.append(pts[0])
 draw_polyline(pts,INK,4,true)

func _draw():
 if mode==RESULT and result_time>=38.0/60:
  results()
  return
 var t = 0.0 if mode==MENU else song_time
 var frame = minf(t*60.0,camera.size()-1)
 var f = cursor if mode==REVIEW else floori(frame)
 var c = camera[f]
 var nxt = camera[mini(f+1,camera.size()-1)]
 var pan = lerpf(c[0],nxt[0],frame-f)
 var dy = lerpf(c[1],nxt[1],frame-f)*0.8
 var z = lerpf(c[2],nxt[2],frame-f)
 var center = Vector2(640+pan*1.18,341+dy)
 var size = Vector2(1280,720)*(1.15+z)
 draw_texture_rect(ROOM,Rect2(center-size/2,size),false)
 stage_lights(f,center,(1.15+z)*4/3)
 var bulbs = [98,90,74,62,60,71,86,97,96,84,69,60,63,77,92,98,93]
 for n in bulbs.size():
  var pt = center+Vector2(160+40*n-480,bulbs[n]-270)*(1.15+z)*4/3
  var pulse = pow(0.5+0.5*cos(t*2.36-n*0.79),2)
  for layer in 4:
   draw_circle(pt,[22,15,10,6][layer],Color(1,0.79,0.47,pulse*[0.051,0.078,0.149,0.37][layer]))
 var windows = [[174,237],[206,284],[245,265],[287,236],[307,266],[377,219],[389,263],[577,226],[597,201],[657,279],[695,270],[748,231],[773,258],[792,252]]
 for n in windows.size():
  var pt = center+Vector2(windows[n][0]-480,windows[n][1]-270)*(1.15+z)*4/3
  draw_rect(Rect2(pt-Vector2(2,3),Vector2(6,7)),Color(1,0.88,0.64,0.68*pow(maxf(0,sin(t*0.96+n*4.11)),2)))
 var u = fmod(t+2.5,6.66667)/1.35
 if u<1:
  var pt = Vector2(center.x+(-280 if int((t+2.5)/6.66667)%2 else 350)-210*u,132+dy+64*u)
  for m in 12:
   draw_line(pt+Vector2(5,-1.52)*m,pt+Vector2(5,-1.52)*(m+1),Color(1,0.92,0.82,0.74*sin(PI*u)*(1-m/12.0)),2,true)
  draw_circle(pt,2,Color(1,1,0.95,0.92*sin(PI*u)))
 for n in 18:
  var pulse = pow(maxf(0,sin(t*1.55+n*2.39)),4)
  if pulse<0.04:
   continue
  var loc = Vector2(center.x+(n*197)%1040-520+6*sin(t*0.45+n),110+dy+(n*71)%92+5*cos(t*0.56+n))
  var r = 1+roundi(3*pulse)
  var tint = Color(1.0,0.93,0.74,0.68*pulse)
  draw_line(loc-Vector2(r,0),loc+Vector2(r,0),tint,1)
  draw_line(loc-Vector2(0,r+1),loc+Vector2(0,r+1),tint,1)
 for bar in 17:
  var h = 4+motion[f][7+bar]
  var pt = center+Vector2(bar*9.2-106,-59)*(1.15+z)*2/3
  draw_rect(Rect2(pt.x,pt.y-h,4,h*2),TEAM[int(bar>=8)])
 club_draw(f,pan)
 if f>=FLIGHT_IN and f<FLIGHT_OUT:
  var fade = clampf(minf(f-FLIGHT_IN,FLIGHT_OUT-1-f)/12.0,0.0,1.0)
  var plate = flight.fetch(f-FLIGHT_IN)
  if plate:
   draw_texture(plate,Vector2(0,56),Color(1,1,1,fade))
 for side in 2:
  var age = t-last[side]
  var pose = 0
  if age>=0 and age<0.34:
   pose = lane[side]+1
   if age>=0.235:
    pose = lane[side]+10
   if age>=0.295:
    pose = lane[side]+6
  elif age>=0.34:
   pose = int(motion[f][6])
  if mode==MENU:
   pose = 0
  if mode in [OUTRO,REVIEW,RESULT] or (side!=player and mode!=MENU):
   pose = int(frames[f][side])
  var foot = Vector2(640+(2*side-1)*267*(1+z)+pan*1.46,580+dy+245*z)
  draw_set_transform(foot,0,Vector2(1,0.17))
  draw_circle(Vector2(0,-80),145,INK)
  draw_set_transform(Vector2.ZERO)
  var rect = Rect2(foot-Vector2(278,511)*(1+z),Vector2(556,528)*(1+z))
  draw_texture_rect(art[side][pose],rect,false,Color.WHITE if side==player or mode!=MENU else Color(0.65,0.61,0.75))
 for side in 2:
  var x = (-107 if side==0 else 1014)+pan*1.82+motion[f][side*3+1]
  var y = 629-681+dy*1.25+motion[f][side*3+2]
  draw_texture_rect_region(NOD if motion[f][side*3]>0 else FRONT,Rect2(x,y,403,681),Rect2(side*1115,0,557,941))
 draw_rect(Rect2(0,0,1280,56),INK)
 draw_rect(Rect2(0,604,1280,116),INK)
 if mode==MENU:
  label(640,41,"TWINKLE   DUET      /      S T A R G A Z E R",27)
  label(640,261,"SELECT",18)
  label(640,310,"<  "+NAMES[player].to_upper()+"  >",32,TEAM[player])
  label(640,353,"EASY" if easy else "FULL",22)
  label(640,560,"F1   Frame viewer       F2   Star flight       F3   Opening       F4   Homecoming",19)
  label(640,598,"LEFT / RIGHT   Singer      UP / DOWN   Chart      - / =   Offset  %d ms" % roundi(offset*1000),20)
  label(640,651,"ENTER    /    PLAY",32,TEAM[player])
  label(640,698,"D    F    J    K    or arrow keys      •      SPACE   Pause      R   Retry      ESC   Menu",19)
  return
 if mode==REVIEW:
  label(640,37,"FRAME %04d   /   %04d      %.3f s" % [cursor,frames.size()-1,song_time],24)
  for j in 2:
   label(320+j*640,644,NAMES[j]+"   /   "+POSES[int(frames[cursor][j])],26,TEAM[j])
  label(640,693,"LEFT / RIGHT   Frame       UP / DOWN   Second       SPACE   Play / Pause       ESC   Menu",19)
  return
 label(215,37,"%s   /   %07d" % [NAMES[player].to_upper(),score],24,TEAM[player])
 var share = 0.5+display_balance
 var split = 440+400*share
 draw_rect(Rect2(440,21,400,14),TEAM[1])
 draw_rect(Rect2(440,21,400*share,14),TEAM[0])
 draw_rect(Rect2(split-2,16,4,24),WHITE)
 label(393,35,"%d%%" % roundi(share*100),18,TEAM[0])
 label(887,35,"%d%%" % (100-roundi(share*100)),18,TEAM[1])
 label(1060,37,"%03d  COMBO" % combo,24)
 draw_rect(Rect2(0,51,1280*minf(1.0,song_time/length_sec),5),TEAM[player])
 if mode==RESULT:
  results()
  return
 if mode==OUTRO:
  return
 if mode==PAUSE:
  draw_rect(Rect2(0,0,1280,720),Color(0.06,0.05,0.15,0.76))
  label(640,223,"PAUSED",44,TEAM[player])
  label(640,310,"%07d    /    %.1f%%" % [score,100.0*score/maxi(1,total*1000)],36)
  label(640,372,"Perfect %d     Great %d     Good %d     Miss %d" % counts,24)
  label(640,425,"BEST COMBO    %d" % best,23)
  label(640,529,"SPACE   Resume      R   Retry      ESC   Menu",22,TEAM[player])
  return
 var origin = 326+624*player
 draw_rect(Rect2(origin-227,58,454,606),Color(0.05,0.04,0.15,0.14))
 for i in 4:
  var x = origin-168+i*112
  arrow(x,636,i,WHITE if song_time-flash[i]<0.11 else Color("9095b5"))
  label(x,701,"DFJK"[i],22,COLORS[i])
 for note in notes:
  var dt = note[0]-song_time
  if dt>1.12:
   break
  if note[1]==player and not note[3]:
   var speed = 515 if easy else 690
   var y = 636 if note[5]>=0 else minf(636,636-dt*speed)
   var x = origin-168+note[2]*112
   if note[4]>0 and y>=82:
    var top = maxf(70,636-(dt+note[4])*speed)
    var color = COLORS[note[2]]
    draw_line(Vector2(x,top),Vector2(x,y),INK,30)
    draw_line(Vector2(x,top),Vector2(x,y),color,23)
    draw_line(Vector2(x-5,top),Vector2(x-5,y),WHITE,3)
    draw_circle(Vector2(x,top),11,color)
    draw_line(Vector2(x-7,top),Vector2(x+7,top),WHITE,3)
    if note[5]>=0:
     var progress = clampf(-dt/note[4],0,1)
     draw_arc(Vector2(x,636),43,0,TAU,44,color,4,true)
     draw_arc(Vector2(x,636),48,-PI/2,-PI/2+TAU*progress,44,WHITE,3,true)
   if y>=82:
    arrow(origin-168+note[2]*112,y,note[2],COLORS[note[2]])
 label(950-624*player,655,"AUTO   /   "+NAMES[1-player].to_upper(),19,TEAM[1-player])
 var age_mark = song_time-marked_at
 if age_mark>=0 and age_mark<0.92:
  var pop = smoothstep(0.0,0.13,age_mark)*(1.0-smoothstep(0.65,0.92,age_mark))
  var y = 60+roundi(pop*51)
  if y>77:
   label(640,y,"%d   COMBO" % milestone,roundi(19+12*pop),Color("ffe794"))
 if song_time-stamp<0.42:
  label(640,324,verdict,25,TEAM[player] if combo else WHITE)
  label(640,365,str(combo),30)
