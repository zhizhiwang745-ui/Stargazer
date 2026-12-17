extends SceneTree
func _initialize():
 run.call_deferred()
func run():
 var game=load("res://Main.tscn").instantiate()
 root.add_child(game)
 await process_frame
 for key in [KEY_F1,KEY_RIGHT,KEY_UP,KEY_END,KEY_HOME,KEY_ESCAPE]:
  var event = InputEventKey.new()
  event.pressed = true
  event.keycode = key
  game._input(event)
  assert(game.cursor=={KEY_F1:0,KEY_RIGHT:1,KEY_UP:61,KEY_END:8527,KEY_HOME:0,KEY_ESCAPE:0}[key])
  await process_frame
 assert(game.mode==game.MENU)
 assert(game.flight.offsets.size()==2081)
 assert(game.encore.offsets.size()==189)
 var shortcut = InputEventKey.new()
 shortcut.pressed=true
 assert(game.club.offsets.size()==3386)
 for key in [KEY_F3,KEY_F4]:
  shortcut.keycode=key
  game._input(shortcut)
  assert(game.mode==game.REVIEW and game.running)
  assert(game.cursor==(0 if key==KEY_F3 else 6540))
  shortcut.keycode=KEY_SPACE
  game._input(shortcut)
  assert(not game.running)
  for f in [119,825,1430,2240,2870,3519,3599,3600,4334,4335,4494,4495,6253,6254,6414,6415,6613,6614,6810,7060,7452,7950,8221,8413,8414,8527]:
   game.seek_frame(f)
   var id=game.club_index(f)
   if f<4495 or (6254<=f and f<8528):
    assert(id==(floori(f/2.0) if f<4495 else 2248+floori((f-6254)/2.0)))
    assert(game.club.fetch(id)!=null and game.club.size==Vector2i(1024,488))
   else:
    assert(id==-1)
   await process_frame
  shortcut.keycode=KEY_ESCAPE
  game._input(shortcut)
  assert(game.mode==game.MENU)
 print("OPENING / HOMECOMING / F3 / F4 PASS")
 shortcut.keycode=KEY_F2
 game._input(shortcut)
 assert(game.mode==game.REVIEW and game.running and game.cursor==4200)
 shortcut.keycode=KEY_SPACE
 game._input(shortcut)
 assert(not game.running)
 for f in [4334,4335,4386,4411,4434,4495,4974,4975,5135,5614,5615,6254,6255,6291,6325,6348,6360,6414,6415,4800]:
  game.seek_frame(f)
  if f>=4335 and f<6415:
   assert(game.flight.fetch(f-4335)!=null)
   assert(game.flight.size==Vector2i(1280,488) and game.flight.current==f-4335)
  await process_frame
 shortcut.keycode=KEY_ESCAPE
 game._input(shortcut)
 assert(game.mode==game.MENU)
 for j in [0,88,187]:
  assert(game.encore.fetch(j)!=null and game.encore.size==Vector2i(1280,720))
 print("FLIGHT / SEEK / ENCORE PASS")
 var start_usec = Time.get_ticks_usec()
 for i in range(600,720):
  game.flight.fetch(i)
 print("Plate decode ms/frame ",(Time.get_ticks_usec()-start_usec)/120000.0)
 for side in 2:
  game.player=side
  game.start()
  var probe = [0,side,0,false,0.0,-1]
  game.resolve(probe,0)
  assert(game.balance*(1 if side==0 else -1)>0)
  game.balance = 0.0
  probe[3]=false
  game.resolve(probe,3)
  assert(game.balance*(1 if side==0 else -1)<0)
 print("DUEL PASS")
 for side in 2:
  for easy in [true,false]:
   game.player=side
   game.easy=easy
   game.start()
   await process_frame
   var actions = []
   for note in game.notes:
    if note[1]==side:
     actions.append([note[0],true,note[2]])
     actions.append([note[0]+(note[4] if note[4]>0 else 0.015),false,note[2]])
   actions.sort_custom(func(a,b):return a[0]<b[0])
   var overlap = 0
   for action in actions:
    game.song_time = action[0]
    game.sustain()
    var key = InputEventKey.new()
    key.keycode = game.KEYS[action[2]]
    key.pressed = action[1]
    game._input(key)
    if game.keys_down.size()>1:
     overlap+=1
   assert(game.keys_down.is_empty())
   print("overlapping inputs ",overlap)
   game.finish()
   game._process(1.95)
   assert(game.mode==game.OUTRO)
   game._process(0.06)
   assert(game.mode==game.RESULT)
   assert(game.score==game.total*1000)
   assert(game.milestone==floori(game.total/100.0)*100)
   game._process(0.31)
   await process_frame
   game._process(0.49)
   await process_frame
   game._process(2.7)
   print([side,easy,game.total,game.score])
   await process_frame
 game.start()
 for note in game.notes:
  if note[1]==game.player and note[4]>0.25:
   game.song_time=note[0]
   game.hit(note[2])
   game.song_time+=0.06
   game.sustain(note[2])
   assert(game.counts[3]==1)
   print("EARLY RELEASE PASS")
   break
 game.start()
 for note in game.notes:
  if note[1]==game.player and note[4]>0.3:
   game.song_time=note[0]
   var e = InputEventKey.new()
   for step in [[note[2],true],[note[2]+4,true],[note[2],false],[-1,true],[note[2]+4,false],[note[2],true],[-1,true]]:
    e.keycode = KEY_SPACE if step[0]<0 else game.KEYS[step[0]]
    e.pressed = step[1]
    game._input(e)
   assert(game.mode==game.PLAY and not note[3])
   game.song_time+=note[4]
   game.sustain()
   assert(game.score==1000)
   print("PAUSE AND ALIAS PASS")
   break
 game.start()
 game.song_time=18.0
 game._process(0.0)
 assert(game.counts[3]>0)
 game.finish()
 assert(game.counts[3]==game.total)
 game.audio.stop()
 game.audio.stream = null
 await create_timer(0.45).timeout
 game.chime.stop()
 game.queue_free()
 await process_frame
 await process_frame
 print('PASS')
 quit()
