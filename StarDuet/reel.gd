extends RefCounted
# Independently compressed frames indexed by absolute audio time.
# Keep a single reusable texture. Skipping straight to a frame works on a
# slow PC too, without waiting for a video decoder to catch up.
var source: FileAccess
var offsets = PackedInt64Array()
var texture: ImageTexture
var current := -1
var size := Vector2i.ZERO

func _init(path: String):
 source = FileAccess.open(path,FileAccess.READ)
 if source == null or source.get_buffer(4).get_string_from_ascii() != "V8SC":
  push_error("Missing or invalid plate " + path)
  return
 var count = source.get_32()
 for i in range(count+1):
  offsets.append(source.get_32())
 assert(offsets[-1]==source.get_length())

func fetch(index: int) -> ImageTexture:
 if index==current or index<0 or index+1>=offsets.size():
  return texture
 source.seek(offsets[index])
 var frame = Image.new()
 if frame.load_jpg_from_buffer(source.get_buffer(offsets[index+1]-offsets[index]))!=OK:
  push_error("Bad plate frame %d" % index)
  return texture
 if texture==null:
  size=frame.get_size()
  texture=ImageTexture.create_from_image(frame)
 else:
  texture.update(frame)
 current=index
 return texture
