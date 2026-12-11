# 沙丘词典 · 林子大了 展览版

PSA 展览版把词条、世界地图和回声放在同一个页面。中间地图切换词条时，左右两栏会同步更新。

| 区域 | 内容 |
| --- | --- |
| 左侧 · Entry | 词条释义、出处和例子 |
| 中间 · 世界地图 | 浏览词条、查看词条之间的关联、启动 Flythrough |
| 右侧 · Echoes | 当前词条的笔记与回声 |

## 本地运行

首次下载时，克隆 `psa` 分支。

```bash
git clone --branch psa --single-branch https://github.com/Yiqi71/dunes_dictionary_public.git
cd dunes_dictionary_public
```

如果已经下载，直接进入本地 `psa` 项目目录。然后在项目根目录启动静态服务器。

```bash
python3 -m http.server 8000
```

在浏览器打开 [http://localhost:8000/combined.html](http://localhost:8000/combined.html)。展示期间保持服务器运行。

## Flythrough

在三栏页面点击 **Flythrough**，地图会依次聚焦各个词条，左右两栏同步切换并自动滚动。播放期间，菜单、收藏、点赞和投票等控件会隐藏。移动鼠标即可显示 **Stop Flythrough**，停止后控件会恢复。

默认从「可供性」开始。如果已经选中其他词，播放会从当前词接着走。

1. 可供性
2. 非场所
3. 机构
4. 全景敞视
5. 叙事内镜
6. 阈限空间
7. 廓落
8. 心理地理学
9. 褶子城市
10. 诺利地图

## 主要文件

| 文件或目录 | 用途 |
| --- | --- |
| `combined.html` | 三栏展示入口 |
| `index.html` | 世界地图、词条卡片和导航 |
| `entry-panel.html`、`echoes-panel.html` | 左侧词条和右侧回声 |
| `content/data.json` | 展览词库、默认词条及 Flythrough 顺序 |
| `content/images/` | 词条和回声配图 |
| `assets/fonts/subsets/` | 按界面、词条和语言加载的 WOFF2 字体子集 |
