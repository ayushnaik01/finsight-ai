import { Suspense } from "react";
import ChatClient from "./chat-client";

export const metadata = { title: "Chat — FinSight AI" };

export default function ChatPage() {
  return (
    <Suspense fallback={null}>
      <ChatClient />
    </Suspense>
  );
}
