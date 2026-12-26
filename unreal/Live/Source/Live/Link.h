#pragma once
#include "CoreMinimal.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "SocketSubsystem.h"
#include "Sockets.h"
#include "IPAddress.h"

// Listens to the mirrors project in TouchDesigner, exactly like its own monitor (visuals.toe) does. Only reads, never sends.
// Port 10501, Touch Out CHOP, format read off the wire 2026-12-25 (TouchDesigner 2025.33230):
//   32 bytes: u32 0xE4324DDC, f32 time, u32 number, u32 0, u32 size, f32 rate, f32, u32      then `size` bytes:
//   24 bytes: u32 0xDDE53D38, f32 first sample, u32 number, u32 0, f32 kind (1 = values, 2 = names), f32 end sample (kind 2: channels), then f32 [channel][sample]
// Port 10503, Touch Out DAT: u32 0xE4D3AB82, u32 number, u32 1, u32 1, u32 1, u32 header size (28), u32 text size, text
class FLink : public FRunnable
{
public:
    FString Host; int32 Port; bool bText;
    FLink(const FString& H, int32 P, bool T) : Host(H), Port(P), bText(T) { Thread = FRunnableThread::Create(this, *FString::Printf(TEXT("Link%d"), P), 0, TPri_AboveNormal); }
    virtual ~FLink() { bStop = true; if (Thread) { Thread->Kill(true); delete Thread; } }
    virtual void Stop() override { bStop = true; }

    // newest values; Age in seconds since they arrived
    bool Values(TArray<float>& Out, double& Age) { FScopeLock L(&Lock); Age = FPlatformTime::Seconds() - Arrived; Out = Latest; return Latest.Num() > 0; }
    FString Text(double& Age) { FScopeLock L(&Lock); Age = FPlatformTime::Seconds() - Arrived; return Words; }
    FThreadSafeCounter Count; TAtomic<bool> bConnected{false};

    virtual uint32 Run() override
    {
        ISocketSubsystem* SS = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
        while (!bStop)
        {
            TSharedRef<FInternetAddr> A = SS->CreateInternetAddr(); bool bOk = false; A->SetIp(*Host, bOk); A->SetPort(Port);
            FSocket* S = SS->CreateSocket(NAME_Stream, TEXT("live"), A->GetProtocolType()); S->SetNoDelay(true);
            if (bOk && S->Connect(*A)) { bConnected = true; Buf.Reset(); Read(S); bConnected = false; }
            S->Close(); SS->DestroySocket(S);
            for (int32 i = 0; i < 10 && !bStop; ++i) FPlatformProcess::Sleep(.1f);
        }
        return 0;
    }

private:
    FRunnableThread* Thread = nullptr; TAtomic<bool> bStop{false}; FCriticalSection Lock; TArray<float> Latest; FString Words; double Arrived = -1e9; TArray<uint8> Buf;
    template <class T> static T Get(const uint8* P) { T X; FMemory::Memcpy(&X, P, sizeof X); return X; }

    void Read(FSocket* S)
    {
        uint8 Tmp[65536];
        while (!bStop)
        {
            if (!S->Wait(ESocketWaitConditions::WaitForRead, FTimespan::FromMilliseconds(200))) continue;
            int32 N = 0; if (!S->Recv(Tmp, sizeof Tmp, N) || N <= 0) return;
            Buf.Append(Tmp, N); int32 At = 0;
            while (true)
            {
                const uint8* P = Buf.GetData() + At; const int32 Left = Buf.Num() - At; const int32 HS = bText ? 28 : 32; if (Left < HS) break;
                if (Get<uint32>(P) != (bText ? 0xE4D3AB82u : 0xE4324DDCu)) { ++At; continue; }               // lost the thread: look for the next packet
                const uint32 Size = Get<uint32>(P + (bText ? 24 : 16)); if (Size > 1u << 22) { ++At; continue; }
                if ((uint32)Left < HS + Size) break;
                bText ? Words_(P + HS, Size) : Packet(P + HS, Size); At += HS + Size;
            }
            Buf.RemoveAt(0, At, EAllowShrinking::No);
        }
    }
    void Words_(const uint8* P, uint32 N)
    {
        TArray<ANSICHAR> Z((const ANSICHAR*)P, N); Z.Add(0); FString T(UTF8_TO_TCHAR(Z.GetData())); T.TrimEndInline(); FScopeLock L(&Lock); Words = MoveTemp(T); Arrived = FPlatformTime::Seconds(); Count.Increment();
    }
    void Packet(const uint8* P, uint32 N)
    {
        if (N < 24 || Get<uint32>(P) != 0xDDE53D38u || Get<float>(P + 16) != 1.f) return;                     // names: the order is fixed, see Show.cpp
        const int32 Samples = FMath::RoundToInt(Get<float>(P + 20) - Get<float>(P + 4)); const int32 Total = (N - 24) / 4; if (Samples < 1 || Total % Samples) return;
        const int32 Ch = Total / Samples; FScopeLock L(&Lock); Latest.SetNumUninitialized(Ch);
        for (int32 i = 0; i < Ch; ++i) Latest[i] = Get<float>(P + 24 + 4 * (i * Samples + Samples - 1));       // the newest sample counts
        Arrived = FPlatformTime::Seconds(); Count.Increment();
    }
};
