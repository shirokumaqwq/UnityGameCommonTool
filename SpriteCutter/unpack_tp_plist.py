import os
import re
import xml.etree.ElementTree as ET
from PIL import Image

def to_tuple(s):
    """将字符串 '{x, y}' 或 '{{x,y},{w,h}}' 转换为整数元组"""
    nums = re.findall(r'-?\d+', s)
    return tuple(map(int, nums))

def parse_plist(path):
    """解析 plist 文件内容"""
    try:
        tree = ET.parse(path)
        root_dict = tree.find('dict')
        
        # 寻找 frames 节点
        children = list(root_dict)
        frames_node = None
        for i in range(len(children)):
            if children[i].tag == 'key' and children[i].text == 'frames':
                frames_node = children[i+1]
                break
        
        if frames_node is None: return None

        frames = {}
        keys = frames_node.findall('key')
        dicts = frames_node.findall('dict')
        for key, d in zip(keys, dicts):
            frame_name = key.text
            frame_data = {}
            d_children = list(d)
            for j in range(0, len(d_children), 2):
                k = d_children[j].text
                v = d_children[j+1]
                if v.tag == 'string': frame_data[k] = v.text
                elif v.tag == 'true': frame_data[k] = True
                elif v.tag == 'false': frame_data[k] = False
            
            rect = to_tuple(frame_data['textureRect'])
            frames[frame_name] = {
                'x': rect[0], 'y': rect[1],
                'w': rect[3] if frame_data.get('textureRotated') else rect[2],
                'h': rect[2] if frame_data.get('textureRotated') else rect[3],
                'offset': to_tuple(frame_data['spriteOffset']),
                'size': to_tuple(frame_data['spriteSize']),
                'source_size': to_tuple(frame_data['spriteSourceSize']),
                'rotated': frame_data.get('textureRotated', False)
            }
        return frames
    except Exception as e:
        print(f"解析失败 {path}: {e}")
        return None

def process_single_plist(plist_path, output_root):
    """处理单个 plist 文件及其对应的 png"""
    # 查找对应的图片（支持 .png 或尝试从 plist 内容获取）
    img_path = os.path.splitext(plist_path)[0] + ".png"
    if not os.path.exists(img_path):
        # 针对有些文件叫 xxx.pvr.ccz.plist 的情况
        img_path = plist_path.replace(".plist", ".png")
        if not os.path.exists(img_path):
            print(f"跳过：找不到图片文件 {img_path}")
            return

    # 创建该 plist 专属的输出文件夹
    folder_name = os.path.splitext(os.path.basename(plist_path))[0]
    target_dir = os.path.join(output_root, folder_name)
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)

    print(f"正在处理: {folder_name}...")
    
    big_img = Image.open(img_path).convert("RGBA")
    frames = parse_plist(plist_path)
    if not frames: return

    for name, data in frames.items():
        # 裁剪
        if data['rotated']:
            crop_rect = (data['x'], data['y'], data['x'] + data['size'][1], data['y'] + data['size'][0])
        else:
            crop_rect = (data['x'], data['y'], data['x'] + data['size'][0], data['y'] + data['size'][1])
        
        sprite_img = big_img.crop(crop_rect)
        if data['rotated']:
            sprite_img = sprite_img.rotate(90, expand=True)

        # 居中合成
        src_w, src_h = data['source_size']
        canvas = Image.new('RGBA', (src_w, src_h), (0, 0, 0, 0))
        
        # 坐标计算逻辑
        paste_x = (src_w - data['size'][0]) // 2 + data['offset'][0]
        paste_y = (src_h - data['size'][1]) // 2 - data['offset'][1]
        
        canvas.paste(sprite_img, (paste_x, paste_y))
        
        # 清理文件名防止非法路径，保存
        safe_name = os.path.basename(name)
        canvas.save(os.path.join(target_dir, safe_name))

def batch_process(input_dir, output_dir):
    """遍历文件夹"""
    count = 0
    for root, dirs, files in os.walk(input_dir):
        for file in files:
            if file.lower().endswith(".plist"):
                plist_path = os.path.join(root, file)
                process_single_plist(plist_path, output_dir)
                count += 1
    print(f"\n处理完成！共处理 {count} 个图集。")

if __name__ == "__main__":
    # 配置输入和输出路径
    input_folder = "./"  
    output_folder = "./unpacked_frames" # 输出结果存放处
    
    batch_process(input_folder, output_folder)