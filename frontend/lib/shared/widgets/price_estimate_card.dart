import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '/core/services/price_estimate_service.dart';

/// AracTahmin modelinin otomobil fiyat tahminini gösteren kart.
///
/// İlan sayfasında [autoLoad] ile açılır açılmaz tahmin yapılır ve ilan
/// fiyatının piyasaya göre konumu gösterilir. İlan verme formunda ise kullanıcı
/// düğmeye basınca formdaki bilgilerle tahmin yapılır; [onUsePrice] verilirse
/// tahmini fiyat alanına yazan bir düğme çıkar.
class PriceEstimateCard extends StatefulWidget {
  const PriceEstimateCard({
    super.key,
    required this.buildRequest,
    this.autoLoad = false,
    this.onUsePrice,
  });

  final Map<String, dynamic> Function() buildRequest;
  final bool autoLoad;
  final ValueChanged<int>? onUsePrice;

  @override
  State<PriceEstimateCard> createState() => _PriceEstimateCardState();
}

class _PriceEstimateCardState extends State<PriceEstimateCard> {
  static const _bg = Color(0xFF161B22);
  static const _border = Color(0xFF30363D);
  static const _text = Color(0xFFF0F6FC);
  static const _muted = Color(0xFF8B949E);
  static const _ai = Color(0xFFA78BFA);
  static const _green = Color(0xFF3FB950);
  static const _orange = Color(0xFFF0883E);

  final _service = PriceEstimateService();
  PriceEstimateResult? _result;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    if (widget.autoLoad) _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final result = await _service.estimateCar(widget.buildRequest());
    if (!mounted) return;
    setState(() {
      _result = result;
      _loading = false;
    });
  }

  String _tl(double v) => '${NumberFormat('#,###', 'tr_TR').format(v)} TL';

  @override
  Widget build(BuildContext context) {
    final estimate = _result?.estimate;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: _bg,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: _ai.withValues(alpha: 0.45)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _header(),
          const SizedBox(height: 16),
          if (_loading)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 12),
              child: LinearProgressIndicator(color: _ai, backgroundColor: _border),
            )
          else if (estimate != null)
            _body(estimate)
          else if (_result?.error != null)
            Text(_result!.error!, style: GoogleFonts.inter(fontSize: 14, color: _orange))
          else
            Text(
              'Marka, model yılı, kilometre ve motor bilgilerini girdikten sonra '
              'aracın piyasa değerini tahmin edebilirsiniz.',
              style: GoogleFonts.inter(fontSize: 14, color: _muted),
            ),
          if (!widget.autoLoad) ...[
            const SizedBox(height: 16),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  style: FilledButton.styleFrom(backgroundColor: _ai, foregroundColor: Colors.black),
                  onPressed: _loading ? null : _load,
                  icon: const Icon(Icons.auto_awesome, size: 18),
                  label: Text(estimate == null ? 'Piyasa değerini tahmin et' : 'Yeniden hesapla'),
                ),
                if (estimate != null && widget.onUsePrice != null)
                  OutlinedButton(
                    style: OutlinedButton.styleFrom(foregroundColor: _text, side: const BorderSide(color: _border)),
                    onPressed: () => widget.onUsePrice!(estimate.estimate.round()),
                    child: const Text('Bu fiyatı kullan'),
                  ),
              ],
            ),
          ],
          if (estimate != null) ...[
            const SizedBox(height: 16),
            const Divider(color: _border, height: 1),
            const SizedBox(height: 12),
            Text(
              '${estimate.algorithm} · ${NumberFormat('#,###', 'tr_TR').format(estimate.trainingListings)} '
              'ikinci el ilanla eğitildi · test R² ${estimate.r2.toStringAsFixed(3)} · '
              'araçların yarısında hata %${estimate.medianErrorPercent.toStringAsFixed(1)} altında',
              style: GoogleFonts.inter(fontSize: 12, color: _muted),
            ),
            const SizedBox(height: 4),
            SelectableText(
              'Model: ${estimate.modelSource}',
              style: GoogleFonts.inter(fontSize: 12, color: _ai),
            ),
          ],
        ],
      ),
    );
  }

  Widget _header() {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(color: _ai.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(8)),
          child: const Icon(Icons.auto_awesome, color: _ai, size: 20),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Yapay Zekâ Fiyat Tahmini',
                  style: GoogleFonts.inter(fontSize: 18, fontWeight: FontWeight.w600, color: _text)),
              Text('AracTahmin modeli',
                  style: GoogleFonts.inter(fontSize: 12, fontWeight: FontWeight.w500, color: _ai)),
            ],
          ),
        ),
      ],
    );
  }

  Widget _body(PriceEstimate e) {
    final diff = e.differencePercent;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Tahmini piyasa değeri', style: GoogleFonts.inter(fontSize: 13, color: _muted)),
        const SizedBox(height: 4),
        Text(_tl(e.estimate),
            style: GoogleFonts.inter(fontSize: 28, fontWeight: FontWeight.w700, color: _text)),
        const SizedBox(height: 4),
        Text(
          'Benzer araçların çoğu ${_tl(e.low)} – ${_tl(e.high)} arasında',
          style: GoogleFonts.inter(fontSize: 13, color: _muted),
        ),
        if (diff != null) ...[
          const SizedBox(height: 12),
          _badge(diff),
        ],
        if (e.atCap) ...[
          const SizedBox(height: 8),
          Text(
            'Model 2,45 milyon TL üstündeki fiyatları ayırt edemiyor; gerçek değer daha yüksek olabilir.',
            style: GoogleFonts.inter(fontSize: 12, color: _orange),
          ),
        ],
      ],
    );
  }

  Widget _badge(double diff) {
    final String label;
    final Color color;
    if (diff.abs() < 5) {
      label = 'Fiyat piyasa değerinde';
      color = _ai;
    } else if (diff < 0) {
      label = 'İlan fiyatı piyasanın %${diff.abs().toStringAsFixed(0)} altında';
      color = _green;
    } else {
      label = 'İlan fiyatı piyasanın %${diff.toStringAsFixed(0)} üstünde';
      color = _orange;
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withValues(alpha: 0.6)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(diff < -5 ? Icons.trending_down : diff > 5 ? Icons.trending_up : Icons.check_circle_outline,
              size: 16, color: color),
          const SizedBox(width: 6),
          Text(label, style: GoogleFonts.inter(fontSize: 13, fontWeight: FontWeight.w600, color: color)),
        ],
      ),
    );
  }
}
