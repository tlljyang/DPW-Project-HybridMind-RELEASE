import * as React from "react";
import { cn } from "@/lib/utils";

const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, type, ...props }, ref) => (
  <input
    type={type}
    className={cn(
      "flex h-10 w-full rounded-none border-[3px] border-black bg-background px-3 py-2 text-sm font-bold shadow-[3px_3px_0_#000] focus:bg-teal-50 focus:shadow-[1px_1px_0_#000] outline-none placeholder:text-gray-400 disabled:cursor-not-allowed disabled:opacity-50 transition-all",
      className
    )}
    ref={ref}
    {...props}
  />
));
Input.displayName = "Input";

export { Input };
