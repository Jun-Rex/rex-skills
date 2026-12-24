"""还没收到愿望时拿来试片的占位。每条都是「测试文字 001 一二三」，一看就不是观众写的。

用法：python placeholder.py 1000
      写到 ~/愿望灯/试片/，里面的 上画面.json 带「测试」标记，出片会打上「测试版」。"""
import os, random, sys
import sort_wishes as 处, paths

数字 = '一二三四五六七八九十'

def 占位(条数):
    骰 = random.Random(20261224); 位 = max(3, len(str(条数)))
    for i in range(1, 条数 + 1):
        尾 = (数字 * 2)[:骰.choice([0, 2, 3, 5, 5, 7, 8, 10, 12, 15])]      # 长短不一，最长也在灯上写得下的范围里
        yield f'测试文字 {i:0{位}d} {尾}'.strip()

def 做(条数, 夹=None):
    夹 = 夹 or paths.家 + '/试片'; os.makedirs(夹, exist_ok=True)
    文件 = os.path.join(夹, '愿望.txt')
    with open(文件, 'w', encoding='utf-8') as f: f.write('\n'.join(占位(条数)) + '\n')
    果 = 处.跑(文件, 夹)
    if len(果.上画面) != 条数 or not 果.测试: raise SystemExit(f'要 {条数} 条，出来 {len(果.上画面)} 条')
    return 果

if __name__ == '__main__':
    if len(sys.argv) < 2 or not sys.argv[1].isdigit(): raise SystemExit(__doc__)
    做(int(sys.argv[1]), *sys.argv[2:3])
