import "./globals.css";
import Nav from "./Nav";

export const metadata = {
  title: "Bambu 人员与访问管理",
  description: "人员档案、来源 IP 绑定、应用访问黑名单与审计",
};

export default function RootLayout({ children }) {
  return (
    <html lang="zh-CN">
      <body>
        <Nav />
        {children}
      </body>
    </html>
  );
}
