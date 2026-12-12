import { Link } from "react-router-dom";
import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

const VARIANTS = {
  primary: "bg-gradient-to-r from-primary to-[#1D4ED8] text-white font-bold hover:from-primary-hover hover:to-[#1E40AF] shadow-[0_1px_2px_rgba(23,43,77,0.08),0_6px_16px_-6px_rgba(37,99,235,0.45)]",
  secondary: "border border-edge bg-surface text-ink hover:border-edge-strong hover:bg-raised shadow-[0_1px_2px_rgba(23,43,77,0.04)]",
  ghost: "text-dim hover:bg-raised hover:text-ink",
  danger: "border border-red-200 bg-red-50 text-high hover:bg-red-100",
};
const SIZES = { sm: "h-9 px-3 text-sm gap-1.5", md: "h-11 px-5 text-[0.95rem] gap-2", lg: "h-13 px-7 text-base gap-2.5" };

/** Button or router link with consistent styling. Pass `to` to render a Link. */
export default function Button({ variant = "primary", size = "md", icon, iconRight, to, href, className, children, ...props }) {
  const classes = cn(
    "inline-flex items-center justify-center rounded-lg font-semibold whitespace-nowrap transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50",
    VARIANTS[variant], SIZES[size], className
  );
  const content = (
    <>
      {icon && <Icon name={icon} className="h-[1.1em] w-[1.1em]" />}
      {children}
      {iconRight && <Icon name={iconRight} className="h-[1.1em] w-[1.1em]" />}
    </>
  );
  if (to) return <Link to={to} className={classes} {...props}>{content}</Link>;
  if (href) return <a href={href} className={classes} {...props}>{content}</a>;
  return <button type="button" className={classes} {...props}>{content}</button>;
}
