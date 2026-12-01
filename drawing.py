import numpy as np
import matplotlib.pyplot as plt
import csv
import os
import sys
from datetime import datetime, timedelta
from matplotlib.dates import DateFormatter, HourLocator, date2num

def get_desktop_path():
    """获取Windows桌面路径"""
    return os.path.join(os.path.expanduser("~"), "Desktop")

def select_csv_file():
    """选择现有的记录文件"""
    csv_files = [f for f in os.listdir() if f.endswith('.csv')]
    if not csv_files:
        print("没有找到CSV文件。")
        sys.exit(1)

    # 与 data.py 保持一致：按修改时间倒序排列
    csv_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)

    print("可用的CSV文件：")
    for i, file in enumerate(csv_files, 1):
        print(f"{i}. {file}")
        
    while True:
        try:
            choice = input("请输入要打开的文件编号（或输入q退出）：").strip()
            if choice.lower() == 'q':
                sys.exit(0)
                
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(csv_files):
                return csv_files[choice_idx]
            else:
                print("错误：请输入有效的文件编号！")
        except ValueError:
            print("错误：请输入一个数字！")

def load_csv(filename=None):
    if filename is None:
        filename = select_csv_file()
    
    times = []
    scores = []
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            next(reader)  # 跳过表头
            for row in reader:
                time_str, score = row
                time_obj = datetime.strptime(time_str, "%Y-%m-%d-%H-%M")
                times.append(time_obj)
                scores.append(int(score))
        return filename, times, scores
    except FileNotFoundError:
        print(f"错误：文件 '{filename}' 未找到。")
        sys.exit(1)
    except Exception as e:
        print(f"读取文件时出错：{e}")
        sys.exit(1)

def set_chinese_font():
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
    plt.rcParams['axes.unicode_minus'] = False

def get_turning_points(scores):
    """返回 {索引: 位置}，凸拐点（峰）为 'up'，凹拐点（谷）为 'down'。

    把连续相同分数压缩为“平台”。平台的起点和终点都算拐点（平台内部的点不算），
    这两点按平台整体形状统一标注：进入平台为上升则视为凸（峰），
    进入平台为下降则视为凹（谷）；位于数据开头的平台按离开方向反向判定。
    """
    n = len(scores)
    if n == 0:
        return {}

    # 压缩为若干段：(起点, 终点)
    runs = []
    start = 0
    for i in range(1, n):
        if scores[i] != scores[i - 1]:
            runs.append((start, i - 1))
            start = i
    runs.append((start, n - 1))

    def direction(left, right):
        """从 left 点到 right 点的变化方向：+1 上升，-1 下降。"""
        return 1 if scores[right] > scores[left] else -1

    result = {}
    for k, (s, e) in enumerate(runs):
        has_prev = k > 0
        has_next = k < len(runs) - 1
        is_platform = e > s

        d_in = direction(runs[k - 1][1], s) if has_prev else None
        d_out = direction(e, runs[k + 1][0]) if has_next else None

        if has_prev and has_next:
            # 中间段：方向反转是拐点；平台即使趋势不变，起点和终点也算拐点
            if d_in != d_out or is_platform:
                pos = 'up' if d_in == 1 else 'down'
                result[s] = pos
                result[e] = pos
        elif is_platform:
            # 边界平台：起点按离开方向反向判定，终点按进入方向判定
            d = d_in if has_prev else (-d_out if d_out is not None else 0)
            if d:
                pos = 'up' if d == 1 else 'down'
                result[s] = pos
                result[e] = pos

    return result

def get_label_info(scores, times=None, gap_minutes=15):
    """返回 {索引: 'up'/'down'}，表示分数数字显示在该点上方还是下方。

    - 首尾点始终标注，默认显示在上方。
    - 拐点：凸拐点（峰）显示在上方，凹拐点（谷）显示在下方。
    - 时间模式：若传入 times，相邻两条记录间隔严格超过 gap_minutes 分钟时，
      这两个点也标注（若已是拐点则保留其上下位置）。
    """
    n = len(scores)
    if n == 0:
        return {}

    info = {0: 'up', n - 1: 'up'}
    info.update(get_turning_points(scores))

    if times is not None:
        threshold = timedelta(minutes=gap_minutes)
        for i in range(1, n):
            if times[i] - times[i - 1] > threshold:
                info.setdefault(i - 1, 'up')
                info.setdefault(i, 'up')

    return info

def get_label_indices(scores, times=None, gap_minutes=15):
    """返回需要显示分数数字的点的索引（去重、升序）。"""
    return sorted(get_label_info(scores, times, gap_minutes))

def plot_by_session(filename, times, scores):
    set_chinese_font()
    x = np.arange(len(times))
    labels = []
    prev_date = None
    for time in times:
        current_date = time.date()
        if current_date != prev_date:
            labels.append(time.strftime("%Y年%m月%d日\n%H:%M"))
            prev_date = current_date
        else:
            labels.append(time.strftime("%H:%M"))
    
    plt.figure(figsize=(12, 6))

    # 绘制折线
    plt.plot(x, scores, '-', color='blue', linewidth=2)

    # 绘制原始数据点
    plt.plot(x, scores, 'o', color='blue', markersize=6)

    # 添加分数标签：凸拐点在上方，凹拐点在下方
    for i, pos in get_label_info(scores).items():
        if pos == 'up':
            plt.text(x[i], scores[i] + 0.5, str(scores[i]),
                     ha='center', va='bottom', fontsize=9, color='black')
        else:
            plt.text(x[i], scores[i] - 0.5, str(scores[i]),
                     ha='center', va='top', fontsize=9, color='black')

    plt.xticks(x, labels, rotation=45, ha='right')
    plt.xlabel('场次 ')
    plt.ylabel('分数')
    plt.title('上分趋势 (按场次)')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()

    # 保存图像到桌面
    desktop_path = get_desktop_path()
    base_name = os.path.splitext(os.path.basename(filename))[0]
    save_name = f"{base_name}_场次.png"
    save_path = os.path.join(desktop_path, save_name)
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"图像已保存到桌面: {save_path}")
    
    plt.show()

def plot_by_time(filename, times, scores):
    set_chinese_font()
    plt.figure(figsize=(12, 6))

    dates_num = date2num(times)

    # 绘制折线
    plt.plot(dates_num, scores, '-', color='blue', linewidth=2)

    # 绘制原始数据点
    plt.plot(dates_num, scores, 'o', color='blue', markersize=6)

    # 添加分数标签：凸拐点在上方，凹拐点在下方
    for i, pos in get_label_info(scores, times).items():
        if pos == 'up':
            plt.text(dates_num[i], scores[i] + 0.5, str(scores[i]),
                     ha='center', va='bottom', fontsize=9, color='black')
        else:
            plt.text(dates_num[i], scores[i] - 0.5, str(scores[i]),
                     ha='center', va='top', fontsize=9, color='black')
    
    ax = plt.gca()

    # 确定横轴的起止范围
    x_start = x_end = None
    if times:
        first_time, last_time = times[0], times[-1]
        # 右侧统一预留一点空隙，避免最后一个数据点贴在边缘
        gap = max((last_time - first_time) * 0.02, timedelta(minutes=5))
        if first_time.minute < 30:
            # 起始时间在该小时的前半段：以该小时整点作为横轴起点
            x_start = first_time.replace(minute=0, second=0, microsecond=0)
        else:
            # 起始时间在该小时的后半段：首个数据点前留一点空隙，
            # 不让它落在 (0, 分数) 的位置上
            x_start = first_time - gap
        x_end = last_time + gap

    # 生成需要显示的整点时间标记
    hour_ticks = []
    prev_hour = None
    prev_date = None

    # 找到数据时间范围内的所有整点
    for time in times:
        current_date = time.date()
        current_hour = time.replace(minute=0, second=0, microsecond=0)

        if prev_date != current_date or (prev_hour is None or current_hour != prev_hour):
            hour_ticks.append(current_hour)
            prev_hour = current_hour
            prev_date = current_date

    # 过滤掉早于横轴起点的整点（例如首点为 16:51 时不再显示 16:00，
    # 否则 matplotlib 会为容纳该刻度而自动扩大左侧范围）
    if x_start is not None:
        hour_ticks = [h for h in hour_ticks if h >= x_start]

    # 生成标签（每天第一个整点显示日期）
    hour_labels = []
    prev_date = None
    for h in hour_ticks:
        current_date = h.date()
        if current_date != prev_date:
            hour_labels.append(h.strftime("%Y年%m月%d日\n%H:%M"))
            prev_date = current_date
        else:
            hour_labels.append(h.strftime("%H:%M"))

    # 设置x轴刻度与显示范围
    if hour_ticks:
        ax.set_xticks(date2num(hour_ticks))
        ax.set_xticklabels(hour_labels, rotation=45, ha='right')
    if x_start is not None:
        ax.set_xlim(date2num(x_start), date2num(x_end))
    
    plt.xlabel('时间')
    plt.ylabel('分数')
    plt.title('上分趋势 (按时间)')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()

    # 保存图像到桌面
    desktop_path = get_desktop_path()
    base_name = os.path.splitext(os.path.basename(filename))[0]
    save_name = f"{base_name}_时间.png"
    save_path = os.path.join(desktop_path, save_name)
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"图像已保存到桌面: {save_path}")
    
    plt.show()

def main():
    print("//////////图像绘制程序//////////")
    # 自动列出并选择CSV文件
    filename, times, scores = load_csv()
    
    mode = input("请选择横轴模式（输入1或2）：\n1. 场次\n2. 时间\n")

    if mode == '1':
        plot_by_session(filename, times, scores)
    elif mode == '2':
        plot_by_time(filename, times, scores)
    else:
        print("无效的选择，请输入1或2。")

if __name__ == "__main__":
    main()