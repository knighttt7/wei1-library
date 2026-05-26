# Django 图书馆管理系统

这是一个可直接在 PyCharm 中打开的 Django 示例项目，包含基础的图书管理与借阅管理功能。

## 功能

- 图书列表、搜索、按状态筛选
- 新增、编辑、删除图书
- 借出图书、归还图书
- 借阅记录列表
- 首页统计面板
- Django Admin 后台

## 运行步骤

1. 在 PyCharm 中打开本项目目录。
2. 创建并激活虚拟环境。
3. 安装依赖：

```bash
pip install -r requirements.txt
```

4. 执行迁移：

```bash
python manage.py migrate
```

5. 创建管理员账号：

```bash
python manage.py createsuperuser
```

6. 启动项目：

```bash
python manage.py runserver
```

7. 浏览器访问：

- 前台：http://127.0.0.1:8000/
- 后台：http://127.0.0.1:8000/admin/

## 默认说明

- 数据库使用 SQLite，文件为 `db.sqlite3`
- 归还图书后会自动恢复库存
- 如果图书库存为 0，则不可借出
