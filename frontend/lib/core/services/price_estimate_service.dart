import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../config/api_config.dart';

/// AracTahmin modelinden gelen fiyat tahmini.
class PriceEstimate {
  final double estimate;
  final double low;
  final double high;
  final double? differencePercent; // ilan fiyatı tahminden yüzde kaç farklı
  final bool atCap;
  final String modelName;
  final String modelSource;
  final String algorithm;
  final int trainingListings;
  final double r2;
  final double medianErrorPercent;
  final double bandPercent;

  PriceEstimate.fromJson(Map<String, dynamic> json)
      : estimate = (json['tahmin'] as num).toDouble(),
        low = (json['alt'] as num).toDouble(),
        high = (json['ust'] as num).toDouble(),
        differencePercent = (json['fark_yuzde'] as num?)?.toDouble(),
        atCap = json['ust_sinirda'] == true,
        modelName = json['model']['ad'] as String,
        modelSource = json['model']['kaynak'] as String,
        algorithm = json['model']['algoritma'] as String,
        trainingListings = json['model']['ilan_sayisi'] as int,
        r2 = (json['model']['r2'] as num).toDouble(),
        medianErrorPercent = (json['model']['ortanca_hata_yuzde'] as num).toDouble(),
        bandPercent = (json['model']['aralik_yuzde'] as num).toDouble();
}

class PriceEstimateResult {
  final PriceEstimate? estimate;
  final String? error;
  const PriceEstimateResult({this.estimate, this.error});
}

/// Otomobil ilanları için `/tahmin/otomobil` uç noktasını çağırır.
class PriceEstimateService {
  static final PriceEstimateService _instance = PriceEstimateService._internal();
  factory PriceEstimateService() => _instance;
  PriceEstimateService._internal();

  /// [car] OtoBul ilan alanlarını taşır: marka_name, model_yili, km, motor_gucu,
  /// motor_hacmi, yakit_tipi, vites, kasa_tipi, cekis, garanti, takas, kimden, fiyat.
  Future<PriceEstimateResult> estimateCar(Map<String, dynamic> car) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.baseUrl}/tahmin/otomobil'),
        headers: const {'Content-Type': 'application/json', 'Accept': 'application/json'},
        body: jsonEncode(car),
      );
      final body = jsonDecode(utf8.decode(response.bodyBytes));
      if (response.statusCode == 200) {
        return PriceEstimateResult(estimate: PriceEstimate.fromJson(body));
      }
      return PriceEstimateResult(
        error: body is Map && body['hata'] != null ? body['hata'] as String : 'Tahmin yapılamadı',
      );
    } catch (e) {
      debugPrint('❌ Fiyat tahmini hatası: $e');
      return const PriceEstimateResult(error: 'Fiyat tahmini servisine ulaşılamadı');
    }
  }
}
