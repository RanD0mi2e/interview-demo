## 浏览器页签什么时候共享同一份线程

- 同一个站点(same-site)
	即协议相同（比如同样使用https），且注册域名 eTLD + 1相同。比如顶级域名 com，你购买了 google 域名，那么你的 eTLD(effective Top-Level Domain) + 1 就是 google.com。
	
- 线程数量达到上限
	内核没有显式指定最大线程数量，而是根据当前设备的硬件设备动态计算的，具体可以看源码 GetMaxRendererProcessCount 相关的逻辑。
	
- 设置了关闭站点隔离参数
	浏览器默认启用站点隔离，可以通过 --disable-site-isolation-trials 之类的参数关闭站点隔离。
	
- 页面之间有直接的脚本交互关系
	如果一个页面通过 `window.open()` 打开另一个页面或者 Iframe 嵌入另一个页面，此时两者属于同一 browsing instance 且存在 `window.opener` 引用，Chromium 倾向于让它们留在同一进程中（BrowsingInstance 相同则默认同进程），以便保持同步访问。
	注：browsing instance 是一组 browsing context 的集合。