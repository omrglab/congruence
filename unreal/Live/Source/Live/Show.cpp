#include "Show.h"
#include "Link.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/KismetSystemLibrary.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "DynamicRHI.h"
#include "RHI.h"
#include "UnrealClient.h"
#include "Containers/Ticker.h"
#include "Misc/FileHelper.h"
#include "Misc/App.h"

static double R(double D) { return FMath::DegreesToRadians(D); }
static float Eye(float V) { return FMath::Pow(FMath::Clamp(V, 0.f, 1.f), 2.2f); }                          // TouchDesigner colours are display values; light adds up linearly
static const float RING = 4.f, ARM = 3.4f, BEAM = 4.5f;                                                       // brightness of this picture, set by eye; not photometric

// ---------------------------------------------------------------- show
ALiveShow::ALiveShow() { PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PrePhysics; RootComponent = CreateDefaultSubobject<USceneComponent>("Root"); }

UStaticMeshComponent* ALiveShow::Mesh(const TCHAR* Name, bool bCollide)
{
    UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/L/mesh/%s.%s"), Name, Name));
    if (!M) UE_LOG(LogTemp, Error, TEXT("LIVE mesh missing: %s"), Name);
    C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(M); C->SetCastShadow(false); C->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
    if (bCollide) C->SetCollisionResponseToAllChannels(ECR_Block);
    C->SetupAttachment(RootComponent); C->RegisterComponent(); return C;
}
UPointLightComponent* ALiveShow::Lamp(float Radius)
{
    UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetCastShadows(false); L->SetIntensityUnits(ELightUnits::Candelas); L->SetAttenuationRadius(Radius); L->SetIntensity(0); L->SetSpecularScale(.3f);
    L->SetupAttachment(RootComponent); L->RegisterComponent(); return L;
}

void ALiveShow::BeginPlay()
{
    Super::BeginPlay(); FString Host = TEXT("127.0.0.1"); int32 Port = 10501, TextPort = 10503;
    FParse::Value(FCommandLine::Get(), TEXT("td="), Host); FParse::Value(FCommandLine::Get(), TEXT("port="), Port); FParse::Value(FCommandLine::Get(), TEXT("textport="), TextPort);
    Values = MakeShared<FLink>(Host, Port, false); Words = MakeShared<FLink>(Host, TextPort, true); Room = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/L/mat/Room.Room"));
    Mesh(TEXT("deck"), true); Mesh(TEXT("building"), true); Box = Mesh(TEXT("box")); bDemo = FParse::Param(FCommandLine::Get(), TEXT("demo")); bGuides = FParse::Param(FCommandLine::Get(), TEXT("guides")); Build(16); Demo(0); Apply(0);
}
void ALiveShow::EndPlay(const EEndPlayReason::Type Why) { Values.Reset(); Words.Reset(); Super::EndPlay(Why); }

void ALiveShow::Build(int32 N)
{
    while (Base.Num() < N)
    {
        Base.Add(Mesh(TEXT("base"))); Yoke.Add(Mesh(TEXT("yoke"))); Mirror.Add(Mesh(TEXT("head"))); Down.Add(Mesh(TEXT("beam"))); Up.Add(Mesh(TEXT("beam")));
        RingL.Add(Lamp(260)); ArmL.Add(Lamp(220)); HitL.Add(Lamp(900)); HitL.Last()->SetSpecularScale(0);
    }
    for (int32 i = 0; i < Base.Num(); ++i) for (USceneComponent* C : TArray<USceneComponent*>{Base[i], Yoke[i], Mirror[i], Down[i], Up[i], RingL[i], ArmL[i], HitL[i]}) C->SetVisibility(i < N);
    Heads.SetNum(N); Shown = N;
}

// Without TouchDesigner (key P): a slow cone, only so there is something to look at
void ALiveShow::Demo(double T)
{
    const int32 N = Heads.Num(); Laser = FVector(0, 0, 7);
    for (int32 i = 0; i < N; ++i)
    {
        FHead& H = Heads[i]; const double F = R(-90 + 360. * i / N), W = FMath::Square(FMath::Sin(2 * PI * (i + .5) / N)); H.Pos = FVector(2.5 * cos(F), 2.5 * sin(F), 1.235);
        const FVector Aim(.9 * cos(F + 2.4 + .5 * sin(T * .4)), .9 * sin(F + 2.4 + .5 * sin(T * .4)), 3.2 + .5 * sin(T * .7)); const FVector A = (H.Pos - Laser).GetSafeNormal(), S = ((Aim - H.Pos).GetSafeNormal() - A).GetSafeNormal();
        const double Yaw = FMath::RadiansToDegrees(F) - 90; H.Tilt = FMath::RadiansToDegrees(FMath::Asin(S.Z)); H.Pan = FMath::UnwindDegrees(FMath::RadiansToDegrees(FMath::Atan2(S.X, -S.Y)) - Yaw);
        H.Beam = 1; H.bOn = false; H.Color = FLinearColor(Eye(W), Eye(.8 - .45 * W), Eye(1 - W)); H.Ring = H.Drive = H.Passive = FLinearColor(Eye(1 - W), Eye(.35 + .45 * W), Eye(W)) * .3f;
    }
}

void ALiveShow::Tick(float Dt)
{
    Super::Tick(Dt); const double Now = FPlatformTime::Seconds(); double TextAge; Status = Words->Text(TextAge); if (!Words->bConnected) Status.Reset();      // only sent when it changes
    if (Now - RateT > .5) { Rate = Values->Count.Reset() / FMath::Max(Now - RateT, .01); RateT = Now; }
    const bool bHave = Values->Values(Raw, Age); bLink = bHave && Age < 1;
    TArray<FVector2D> Old; for (const FHead& H : Heads) Old.Add(FVector2D(H.Pan, H.Tilt));
    if (bDemo) { Demo(Now); }
    else if (bHave && Raw.Num() >= 14)
    {
        // 14 layout values, then 16 rows of one value per head: pan tilt on beam  r g b  lr lg lb  ar ag ab  pr pg pb   (touchdesigner/code/visuals.py)
        const int32 N = FMath::RoundToInt(Raw[1]);
        if (N > 0 && N <= 64 && Raw.Num() == 14 + 16 * N)
        {
            if (N != Shown) { Build(N); Old.Reset(); }
            Laser = FVector(Raw[4], Raw[5], Raw[6]); const float* V = Raw.GetData() + 14; auto C = [&](int32 Row, int32 i) { return FLinearColor(Eye(V[Row * N + i]), Eye(V[(Row + 1) * N + i]), Eye(V[(Row + 2) * N + i])); };
            for (int32 i = 0; i < N; ++i)
            {
                FHead& H = Heads[i]; const double F = R(-90 + 360. * i / N); H.Pos = FVector(Raw[2] * cos(F), Raw[2] * sin(F), Raw[3]);
                H.Pan = V[i]; H.Tilt = V[N + i]; H.bOn = V[2 * N + i] > .5f; H.Beam = FMath::Clamp(V[3 * N + i], 0.f, 1.f); H.Color = C(4, i); H.Ring = C(7, i); H.Drive = C(10, i); H.Passive = C(13, i);
            }
        }
    }
    if (Old.Num() == Heads.Num() && Dt > 0) for (int32 i = 0; i < Heads.Num(); ++i) { const double S = FMath::Max(FMath::Abs(Heads[i].Pan - Old[i].X), FMath::Abs(Heads[i].Tilt - Old[i].Y)) / Dt; Heads[i].Speed += (S - Heads[i].Speed) * FMath::Min(1.f, Dt * 12); }
    Apply(Dt);
}

static void Data(UStaticMeshComponent* C, int32 At, const FVector& V) { C->SetCustomPrimitiveDataVector3(At, V); }
static FVector Vec(const FLinearColor& C, float K) { return FVector(C.R, C.G, C.B) * K; }
static void Lit(UPointLightComponent* L, const FLinearColor& C, float K, const FVector& At)
{
    const float M = FMath::Max3(C.R, C.G, C.B); L->SetWorldLocation(At); L->SetLightColor(M > 1e-4f ? C * (1 / M) : FLinearColor::White, true); L->SetIntensity(M * K);
}
static void Span(UStaticMeshComponent* C, const FVector& A, const FVector& B, float Gone, const FLinearColor& Col, float K)      // engine cylinder: 100 high, 100 across. The shader draws the real width inside it
{
    const FVector D = B - A; C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(D).ToQuat(), (A + B) / 2, FVector(.16, .16, D.Size() / 100))); Data(C, 0, A / 100); Data(C, 3, B / 100); Data(C, 6, Vec(Col, K)); C->SetCustomPrimitiveDataFloat(9, Gone);
}

void ALiveShow::Apply(float Dt)
{
    if (Room) { UKismetMaterialLibrary::SetScalarParameterValue(this, Room, "House", House); UKismetMaterialLibrary::SetScalarParameterValue(this, Room, "Haze", Haze); }
    Box->SetWorldTransform(FTransform(FQuat::Identity, ToUE(Laser + FVector(0, 0, .24)), FVector(.32, .19, .45)));
    FCollisionQueryParams Trace(NAME_None, true); Trace.bReturnFaceIndex = false;
    for (int32 i = 0; i < Heads.Num(); ++i)
    {
        FHead& H = Heads[i]; const double F = -90 + 360. * i / Heads.Num(), Yaw = F - 90, P = R(H.Pan + Yaw), T = R(H.Tilt); const FVector At = ToUE(H.Pos);
        // yoke turns about Z, mirror head about the yoke's X. Blender axes -> Unreal: y mirrored
        const FVector X(cos(P), sin(P), 0), Y0(-sin(P), cos(P), 0), Nrm(cos(T) * sin(P), -cos(T) * cos(P), sin(T)), Zh = FVector::CrossProduct(X, -Nrm); auto Turn = [](const FVector& A, const FVector& B, const FVector& C) { return FMatrix(FVector(A.X, -A.Y, A.Z), FVector(-B.X, B.Y, -B.Z), FVector(C.X, -C.Y, C.Z), FVector::ZeroVector).ToQuat(); };
        Base[i]->SetWorldLocationAndRotation(At, FRotator(0, -(Yaw + 180), 0)); Yoke[i]->SetWorldLocationAndRotation(At, Turn(X, Y0, FVector::UpVector)); Mirror[i]->SetWorldLocationAndRotation(At, Turn(X, -Nrm, Zh));
        const float B = H.Beam; const FLinearColor Col = H.Color; const bool bSee = B > .002f || bGuides; const float K = BEAM * FMath::Max(B, bGuides ? .03f : 0.f);
        Data(Base[i], 0, Vec(H.Ring, RING)); Data(Base[i], 3, Vec(H.Ring, RING)); Data(Yoke[i], 0, Vec(H.Drive, ARM)); Data(Yoke[i], 3, Vec(H.Passive, ARM)); const FLinearColor Mean = (H.Drive + H.Passive) * .5f; Data(Mirror[i], 0, Vec(Mean, ARM)); Data(Mirror[i], 3, Vec(Mean, ARM)); Data(Mirror[i], 6, Vec(Col, B * 2.5f));
        Lit(RingL[i], H.Ring, .35f, At - FVector(0, 0, 24)); Lit(ArmL[i], Mean, .10f, At - FVector(0, 0, 4));
        const FVector A = H.Pos - Laser; const double L = A.Size(); const FVector In = A / FMath::Max(L, 1e-6); H.Out = In - 2 * FVector::DotProduct(In, Nrm) * Nrm;
        const bool bFront = FVector::DotProduct(In, Nrm) < 0;                                                     // light on the back of the mirror goes nowhere
        FHitResult Q; const FVector From = At + ToUE(H.Out) * .12; const bool bHit = GetWorld()->LineTraceSingleByChannel(Q, From, From + ToUE(H.Out) * 40, ECC_Visibility, Trace);
        H.Hit = bHit ? Q.ImpactPoint : From + ToUE(H.Out) * 40; H.Reach = (H.Hit - At).Size() / 100; H.Where = !bFront ? TEXT("back of mirror!") : !bHit ? TEXT("out of the room") : H.Out.Z < 0 ? TEXT("DOWN") : TEXT("roof/wall");
        Down[i]->SetVisibility(bSee); Up[i]->SetVisibility(bSee && bFront); HitL[i]->SetVisibility(B > .002f && bHit && bFront);
        if (bSee) { Span(Down[i], ToUE(Laser), At, 0, Col, K); Span(Up[i], At, H.Hit, L, Col, K * .9f); }
        if (bHit) Lit(HitL[i], Col, .55f * B, H.Hit + Q.ImpactNormal * 14);
    }
}

// ---------------------------------------------------------------- camera
struct FView { const TCHAR* Name; FVector O, T; float Lens; };
static const FView VIEWS[] = {{TEXT("wide, front"), {5.2, -9.2, 2.0}, {0, .3, 3.0}, 22}, {TEXT("visitor at the ring"), {3.6, -5.0, 1.65}, {-.3, .4, 2.6}, 20}, {TEXT("close to the units"), {1.59, -3.26, 1.02}, {-.2384, -1.555, 1.545}, 26},
    {TEXT("from above"), {.01, -.6, 6.9}, {0, 0, 1.2}, 15}, {TEXT("low, looking up"), {0, -4.4, .5}, {0, .2, 4.2}, 16}, {TEXT("side, full height"), {11, 0, 3.4}, {0, 0, 3.6}, 24}};
ALivePawn::ALivePawn() { PrimaryActorTick.bCanEverTick = true; Cam = CreateDefaultSubobject<UCameraComponent>("Cam"); RootComponent = Cam; }
void ALivePawn::BeginPlay()
{
    Super::BeginPlay(); FPostProcessSettings& P = Cam->PostProcessSettings; Cam->PostProcessBlendWeight = 1;
#define SET(K, V) P.bOverride_##K = true; P.K = V
    SET(AutoExposureMethod, AEM_Manual); SET(AutoExposureBias, 0.f); SET(AutoExposureApplyPhysicalCameraExposure, false); SET(MotionBlurAmount, 0.f); SET(VignetteIntensity, 0.f); SET(LensFlareIntensity, 0.f); SET(BloomIntensity, .6f); SET(BloomThreshold, -1.f); SET(AmbientOcclusionIntensity, 0.f);
#undef SET
    int32 I = 1; FParse::Value(FCommandLine::Get(), TEXT("view="), I); View(I);
}
void ALivePawn::View(int32 I)
{
    Preset = FMath::Clamp(I, 1, (int32)UE_ARRAY_COUNT(VIEWS)); const FView& V = VIEWS[Preset - 1]; const FVector O = ALiveShow::ToUE(V.O); SetActorLocationAndRotation(O, (ALiveShow::ToUE(V.T) - O).Rotation()); Cam->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(18 / V.Lens)));
}
void ALivePawn::Tick(float Dt)
{
    Super::Tick(Dt); APlayerController* C = Cast<APlayerController>(GetController()); if (!C) return; ALiveHUD* H = Cast<ALiveHUD>(C->GetHUD()); ALiveMode* M = GetWorld()->GetAuthGameMode<ALiveMode>(); ALiveShow* S = M ? M->Show : nullptr; if (!H || !S) return;
    auto Hit = [&](const TCHAR* K) { return C->WasInputKeyJustPressed(FKey(K)); }; auto Held = [&](const TCHAR* K) { return C->IsInputKeyDown(FKey(K)); };
    static const TCHAR* Num[] = {TEXT("One"), TEXT("Two"), TEXT("Three"), TEXT("Four"), TEXT("Five"), TEXT("Six")}; for (int32 i = 0; i < 6; ++i) if (Hit(Num[i])) View(i + 1);
    const bool bLook = Held(TEXT("RightMouseButton")), bPan = Held(TEXT("MiddleMouseButton")), bTurn = Held(TEXT("LeftMouseButton")); float MX = 0, MY = 0; C->GetInputMouseDelta(MX, MY); FRotator Rot = GetActorRotation();
    if (Hit(TEXT("RightMouseButton")) || Hit(TEXT("LeftMouseButton")) || Hit(TEXT("MiddleMouseButton"))) MX = MY = 0;
    if (bLook) { Rot.Yaw += MX * 2.f; Rot.Pitch = FMath::Clamp(Rot.Pitch + MY * 2.f, -89.f, 89.f); SetActorRotation(Rot); }
    else if (bTurn)                                                                                                // round the middle of the ring
    {
        const FVector Mid(0, 0, 250); FVector D = GetActorLocation() - Mid; const FVector Aim = Mid + Rot.Vector() * 0; FRotator Q = D.Rotation(); const double L = D.Size(); Q.Yaw += MX * 2.f; Q.Pitch = FMath::Clamp(Q.Pitch - MY * 2.f, -35.f, 88.f); FVector P = Aim + Q.Vector() * L; P.Z = FMath::Max(P.Z, 15.); SetActorLocationAndRotation(P, (Mid - P).Rotation());
    }
    else if (bPan) SetActorLocation(GetActorLocation() - GetActorRightVector() * MX * 8 - GetActorUpVector() * MY * 8);
    const float Wheel = (Hit(TEXT("MouseScrollUp")) ? 1 : 0) - (Hit(TEXT("MouseScrollDown")) ? 1 : 0); if (Wheel) { if (bLook) Speed = FMath::Clamp(Speed * FMath::Pow(1.25f, Wheel), 30.f, 3000.f); else SetActorLocation(GetActorLocation() + GetActorForwardVector() * Wheel * 40); }
    FVector Go = GetActorForwardVector() * (Held(TEXT("W")) - Held(TEXT("S"))) + GetActorRightVector() * (Held(TEXT("D")) - Held(TEXT("A"))) + FVector::UpVector * (Held(TEXT("E")) - Held(TEXT("Q"))); if (!Go.IsNearlyZero()) SetActorLocation(GetActorLocation() + Go.GetSafeNormal() * Speed * Dt * (Held(TEXT("LeftShift")) ? 3 : 1));
    if (Hit(TEXT("H"))) H->bHelp ^= 1; if (Hit(TEXT("T"))) H->bTable ^= 1; if (Hit(TEXT("N"))) H->bLabels ^= 1; if (Hit(TEXT("Tab"))) H->bStatus ^= 1; if (Hit(TEXT("G"))) S->bGuides ^= 1; if (Hit(TEXT("P"))) S->bDemo ^= 1;
    if (Held(TEXT("Equals"))) S->House = FMath::Min(S->House * (1 + 1.5f * Dt) + .001f, 1.5f); if (Held(TEXT("Hyphen"))) S->House = FMath::Max(S->House * (1 - 1.5f * Dt) - .0005f, 0.f);
    if (Held(TEXT("RightBracket"))) S->Haze = FMath::Min(S->Haze * (1 + 1.5f * Dt), 8.f); if (Held(TEXT("LeftBracket"))) S->Haze = FMath::Max(S->Haze * (1 - 1.5f * Dt), .05f);
    if (Hit(TEXT("V"))) { IConsoleVariable* F = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")); const float Now = F->GetFloat(); F->Set(Now == 120 ? 240.f : Now == 240 ? 0.f : 120.f, ECVF_SetByConsole); }
    if (Hit(TEXT("F11")) || Hit(TEXT("F"))) { UGameUserSettings* U = GEngine->GetGameUserSettings(); const bool bFull = U->GetFullscreenMode() != EWindowMode::Windowed; U->SetFullscreenMode(bFull ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen); U->SetScreenResolution(bFull ? FIntPoint(1600, 900) : U->GetDesktopResolution()); U->ApplyResolutionSettings(false); }
    if (Hit(TEXT("Escape"))) { UGameUserSettings* U = GEngine->GetGameUserSettings(); if (U->GetFullscreenMode() != EWindowMode::Windowed) { U->SetFullscreenMode(EWindowMode::Windowed); U->SetScreenResolution(FIntPoint(1600, 900)); U->ApplyResolutionSettings(false); } }
}

// ---------------------------------------------------------------- overlay
void ALiveHUD::DrawHUD()
{
    Super::DrawHUD(); ALiveMode* M = GetWorld()->GetAuthGameMode<ALiveMode>(); ALiveShow* S = M ? M->Show : nullptr; if (!S || !Canvas) return;
    const float Dt = FApp::GetDeltaTime() * 1000, K = FMath::Max(1.f, Canvas->ClipY / 1080.f); Ms += (Dt - Ms) * .05f; WorstNow = FMath::Max(WorstNow, Dt); if (FPlatformTime::Seconds() > Next) { Worst = WorstNow; WorstNow = 0; Next = FPlatformTime::Seconds() + 1; }
    UFont* Fn = GEngine->GetMediumFont(); const FLinearColor W(.85, .85, .85), Dim(.5, .5, .5), Red(1, .25, .15), Amb(1, .65, .1); float Y = 14 * K, Left = 0; auto Line = [&](const FString& T, FLinearColor C, float X = 16) { for (float O : {1.f}) DrawText(T, FLinearColor(0, 0, 0, .8), Left + X * K + O, Y + O, Fn, K); DrawText(T, C, Left + X * K, Y, Fn, K); Y += 17 * K; };
    if (!bStatus) { if (!S->bLink && !S->bDemo) Line(TEXT("NO SIGNAL from TouchDesigner"), Red); return; }
    if (S->bDemo) Line(TEXT("DEMO PATTERN, not from TouchDesigner (P)"), Amb);
    else if (S->bLink) Line(FString::Printf(TEXT("TouchDesigner: %.0f updates/s"), S->Rate), S->Rate > 100 ? W : Amb);
    else Line(S->Age < 1e8 ? FString::Printf(TEXT("NO SIGNAL from TouchDesigner for %.0f s. Showing the last picture."), S->Age) : FString(TEXT("NO SIGNAL from TouchDesigner. Is mirrors.toe running and playing?  (P = demo pattern)")), Red);
    Line(FString::Printf(TEXT("%.0f fps, slowest frame in the last second %.1f ms"), 1000 / FMath::Max(Ms, .01f), Worst), Ms < 9.f ? Dim : Amb);
    if (!S->bDemo && S->Status.Len()) { TArray<FString> L; S->Status.ParseIntoArrayLines(L); int32 Part = 0; for (const FString& T : L) { if (T.StartsWith(TEXT("----"))) { ++Part; Y += 6 * K; Line(FString::Printf(TEXT("Hand %d"), Part), Dim); continue; } Line(T, T.Contains(TEXT("BLOCKED")) || T.Contains(TEXT("TOO FAST")) ? Red : Part ? Dim : W); } }
    if (bTable)
    {
        Y = 14 * K; Left = Canvas->ClipX - 510 * K; const float Y0 = Y; const TCHAR* Top[] = {TEXT("unit"), TEXT("pan"), TEXT("tilt"), TEXT("deg/s"), TEXT("beam"), TEXT("length"), TEXT("ends at")}; const float X[] = {16, 60, 130, 200, 260, 320, 390}; for (int32 c = 0; c < 7; ++c) { Y = Y0; Line(Top[c], Dim, X[c]); }
        for (int32 i = 0; i < S->Heads.Num(); ++i) { const FHead& H = S->Heads[i]; const float Yi = Y; const FString C[] = {FString::FromInt(i + 1), FString::Printf(TEXT("%.1f"), H.Pan), FString::Printf(TEXT("%.1f"), H.Tilt), FString::Printf(TEXT("%.0f"), H.Speed), FString::Printf(TEXT("%.0f%%"), H.Beam * 100), FString::Printf(TEXT("%.1f m"), H.Reach), H.Where}; for (int32 c = 0; c < 7; ++c) { Y = Yi; Line(C[c], c == 3 && H.Speed > 345 || c == 6 && (H.Where == TEXT("DOWN") || H.Where.StartsWith(TEXT("back"))) && H.Beam > .002f ? Red : W, X[c]); } }
        Left = 0;
    }
    if (bLabels) for (int32 i = 0; i < S->Heads.Num(); ++i) { const FVector P = Project(ALiveShow::ToUE(S->Heads[i].Pos) + FVector(0, 0, 22)); if (P.Z > 0) { DrawText(FString::FromInt(i + 1), FLinearColor(0, 0, 0, .8), P.X + 1, P.Y + 1, Fn, K * 1.3f); DrawText(FString::FromInt(i + 1), W, P.X, P.Y, Fn, K * 1.3f); } }
    static const TCHAR* Help[] = {TEXT("1-6  views       F  full screen       Tab  hide all text       H  this help"), TEXT("left drag  turn round the ring     wheel  nearer/farther     middle drag  shift"), TEXT("right drag + W A S D Q E  fly     wheel meanwhile  speed     Shift  faster"), TEXT("T  table of all units     N  unit numbers     G  dark beams as faint lines"), TEXT("- =  house light     [ ]  haze     V  limit 120 / 240 / none     P  demo pattern")};
    if (bHelp) { Y = Canvas->ClipY - (UE_ARRAY_COUNT(Help) * 17 + 14) * K; for (const TCHAR* T : Help) Line(T, W); } else { Y = Canvas->ClipY - 31 * K; Line(TEXT("H  help"), Dim); }
}

// ---------------------------------------------------------------- start; -measure=FILE measures and leaves
ALiveMode::ALiveMode() { DefaultPawnClass = ALivePawn::StaticClass(); HUDClass = ALiveHUD::StaticClass(); PrimaryActorTick.bCanEverTick = false; }
void ALiveMode::BeginPlay()
{
    Super::BeginPlay(); float Limit = 120; FParse::Value(FCommandLine::Get(), TEXT("limit="), Limit); IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"))->Set(Limit, ECVF_SetByConsole); Show = GetWorld()->SpawnActor<ALiveShow>(); APlayerController* C = GetWorld()->GetFirstPlayerController(); C->bShowMouseCursor = true; FInputModeGameAndUI In; In.SetHideCursorDuringCapture(false); C->SetInputMode(In);
    FString File; if (!FParse::Value(FCommandLine::Get(), TEXT("measure="), File)) return;
    if (ALiveHUD* H = Cast<ALiveHUD>(C->GetHUD())) { H->bTable = FParse::Param(FCommandLine::Get(), TEXT("table")); H->bLabels = FParse::Param(FCommandLine::Get(), TEXT("labels")); H->bHelp = FParse::Param(FCommandLine::Get(), TEXT("help")); }
    struct FB { double T0 = FPlatformTime::Seconds(); TArray<float> Ms, Gpu; int32 Step = 0; }; TSharedPtr<FB> B = MakeShared<FB>(); int32 Len = 10; FParse::Value(FCommandLine::Get(), TEXT("measuretime="), Len);
    FString Press;                                                                                                // -press=T:Two:RightMouseButton/MouseX... simulated input for tests; a/b = b (mouse +100) while a is held
    if (FParse::Value(FCommandLine::Get(), TEXT("press="), Press))
    {
        TArray<FString> K; Press.ParseIntoArray(K, TEXT(":")); TSharedPtr<int32> I = MakeShared<int32>(0);
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([K, I, C, this](float) {
            const int32 At = *I / 4, Ph = *I % 4; ++*I; if (At >= K.Num()) return false; FString A, B; if (!K[At].Split(TEXT("/"), &A, &B)) A = K[At];
            auto Do = [&](const FString& N, EInputEvent E, float V) { C->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(*N), E, V)); };
            if (Ph == 0) Do(A, IE_Pressed, 1); if (Ph == 2 && B.Len()) Do(B, IE_Axis, 100); if (Ph == 3) { Do(A, IE_Released, 0); ALiveHUD* H = Cast<ALiveHUD>(C->GetHUD()); const APawn* P = C->GetPawn(); UE_LOG(LogTemp, Display, TEXT("LIVE press %s -> table %d labels %d help %d status %d guides %d demo %d house %.3f haze %.3f limit %.0f at %s looking %s"), *K[At], H->bTable, H->bLabels, H->bHelp, H->bStatus, Show->bGuides, Show->bDemo, Show->House, Show->Haze, IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"))->GetFloat(), *P->GetActorLocation().ToCompactString(), *P->GetActorRotation().ToCompactString()); }
            return true; }), .1f);
    }
    FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([B, File, Len, this](float) {
        const double T = FPlatformTime::Seconds() - B->T0; if (T < 6) return true;
        if (T < 6 + Len) { B->Ms.Add(FApp::GetDeltaTime() * 1000); B->Gpu.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles())); return true; }
        if (B->Step == 0) { FScreenshotRequest::RequestScreenshot(File + TEXT(".png"), true, false); B->Step = 1; return true; }
        if (T < 8 + Len) return true;
        B->Ms.Sort(); B->Gpu.Sort(); auto At = [](const TArray<float>& A, float Q) { return A[FMath::Min(A.Num() - 1, (int32)(A.Num() * Q))]; }; FIntPoint Sz = GEngine->GameViewport->Viewport->GetSizeXY(); float Sum = 0; for (float X : B->Ms) Sum += X;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("%dx%d frames %d mean %.2f ms = %.0f fps, median %.2f, 99%% %.2f, 99.9%% %.2f, worst %.2f; graphics card median %.2f 99%% %.2f; link %.0f/s\n"), Sz.X, Sz.Y, B->Ms.Num(), Sum / B->Ms.Num(), 1000 * B->Ms.Num() / Sum, At(B->Ms, .5), At(B->Ms, .99), At(B->Ms, .999), B->Ms.Last(), At(B->Gpu, .5), At(B->Gpu, .99), Show->Rate), *(File + TEXT(".txt")));
        FString D; for (const FHead& H : Show->Heads) D += FString::Printf(TEXT("%.5f %.5f %.6f %.6f %.6f %.4f %.4f %.4f\n"), H.Pan, H.Tilt, H.Out.X, H.Out.Y, H.Out.Z, H.Hit.X / 100, -H.Hit.Y / 100, H.Hit.Z / 100); FFileHelper::SaveStringToFile(D, *(File + TEXT("_beams.txt")));
        FPlatformMisc::RequestExit(false); return false; }));
}
